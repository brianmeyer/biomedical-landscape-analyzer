/**
 * API Client for FastAPI Backend
 *
 * Provides type-safe API communication with automatic error handling,
 * retries, and request/response interceptors.
 */

import axios, { AxiosInstance, AxiosError, AxiosRequestConfig } from 'axios';
import type {
  ResearchSession,
  SearchCriteria,
  Paper,
  ChatMessage,
  ChatRequest,
  ChatResponse,
  RefinementRequest,
  RefinementResponse,
  ResearchRequirements,
  HealthStatus,
  APIResponse,
} from '@/types';

class APIClient {
  private client: AxiosInstance;
  private readonly MAX_RETRIES = 3;
  private readonly RETRY_DELAY = 1000;

  constructor(baseURL: string = '/api') {
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        // Add any auth tokens here if needed
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const config = error.config as AxiosRequestConfig & { _retry?: number };

        // Retry logic for network errors
        if (!config || !config._retry) {
          config._retry = 0;
        }

        if (
          config._retry < this.MAX_RETRIES &&
          (!error.response || error.response.status >= 500)
        ) {
          config._retry++;
          await this.delay(this.RETRY_DELAY * config._retry);
          return this.client(config);
        }

        return Promise.reject(this.handleError(error));
      }
    );
  }

  private delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private handleError(error: AxiosError): Error {
    if (error.response) {
      // Server responded with error
      const message = (error.response.data as { detail?: string })?.detail || error.message;
      return new Error(`API Error: ${message}`);
    } else if (error.request) {
      // No response received
      return new Error('No response from server. Please check your connection.');
    } else {
      return new Error(`Request error: ${error.message}`);
    }
  }

  // ============================================================================
  // Session Management
  // ============================================================================

  async createSession(title: string, description: string = ''): Promise<ResearchSession> {
    const { data } = await this.client.post<ResearchSession>('/research/sessions', {
      title,
      description,
    });
    return data;
  }

  async getSession(sessionId: string): Promise<ResearchSession> {
    const { data } = await this.client.get<ResearchSession>(`/research/sessions/${sessionId}`);
    return data;
  }

  async updateSession(
    sessionId: string,
    updates: Partial<ResearchSession>
  ): Promise<ResearchSession> {
    const { data } = await this.client.put<ResearchSession>(
      `/research/sessions/${sessionId}`,
      updates
    );
    return data;
  }

  async deleteSession(sessionId: string): Promise<void> {
    await this.client.delete(`/research/sessions/${sessionId}`);
  }

  async listSessions(): Promise<ResearchSession[]> {
    const { data } = await this.client.get<{ sessions: ResearchSession[] }>('/research/sessions');
    return data.sessions || [];
  }

  // ============================================================================
  // Expert Advisory / Requirements Refinement
  // ============================================================================

  async startRefinement(
    sessionId: string,
    initialData: RefinementRequest
  ): Promise<RefinementResponse> {
    const { data } = await this.client.post<RefinementResponse>(
      `/research/sessions/${sessionId}/refine-requirements`,
      initialData
    );
    return data;
  }

  async continueRefinement(
    sessionId: string,
    userResponse: string
  ): Promise<RefinementResponse> {
    const { data } = await this.client.post<RefinementResponse>(
      `/research/sessions/${sessionId}/refine-requirements`,
      { user_response: userResponse }
    );
    return data;
  }

  async finalizeRequirements(sessionId: string): Promise<ResearchRequirements> {
    const { data } = await this.client.post<ResearchRequirements>(
      `/research/sessions/${sessionId}/finalize-requirements`
    );
    return data;
  }

  // ============================================================================
  // Literature Search
  // ============================================================================

  async searchPubMed(sessionId: string, criteria: SearchCriteria): Promise<{ job_id: string }> {
    const { data } = await this.client.post<{ job_id: string }>('/search/pubmed', {
      session_id: sessionId,
      criteria,
    });
    return data;
  }

  async getSearchResults(sessionId: string, limit: number = 100): Promise<Paper[]> {
    const { data } = await this.client.get<{ results: Paper[] }>(
      `/search/results/${sessionId}`,
      { params: { limit } }
    );
    return data.results || [];
  }

  async getPapers(sessionId: string): Promise<Paper[]> {
    const { data } = await this.client.get<{ papers: Paper[] }>(
      `/research/sessions/${sessionId}/papers`
    );
    return data.papers || [];
  }

  async updatePaper(
    sessionId: string,
    pmid: string,
    updates: Partial<Paper>
  ): Promise<Paper> {
    const { data } = await this.client.put<Paper>(
      `/research/sessions/${sessionId}/papers/${pmid}`,
      updates
    );
    return data;
  }

  // ============================================================================
  // Chat / Orchestrator
  // ============================================================================

  async sendMessage(sessionId: string, request: ChatRequest): Promise<ChatResponse> {
    const { data } = await this.client.post<ChatResponse>(`/chat/${sessionId}`, request);
    return data;
  }

  async getChatHistory(sessionId: string, limit: number = 50): Promise<ChatMessage[]> {
    const { data } = await this.client.get<{ messages: ChatMessage[] }>(
      `/chat/sessions/${sessionId}/messages`,
      { params: { limit } }
    );
    return data.messages || [];
  }

  // ============================================================================
  // Analysis
  // ============================================================================

  async analyzeLandscape(sessionId: string, analysisType: string = 'comprehensive') {
    const { data } = await this.client.post(`/analysis/landscape`, {
      session_id: sessionId,
      analysis_type: analysisType,
    });
    return data;
  }

  async clusterPapers(sessionId: string, numClusters?: number) {
    const { data } = await this.client.post(`/analysis/clustering`, {
      session_id: sessionId,
      num_clusters: numClusters,
    });
    return data;
  }

  async analyzeTrends(sessionId: string) {
    const { data } = await this.client.post(`/analysis/trends`, {
      session_id: sessionId,
    });
    return data;
  }

  async identifyGaps(sessionId: string) {
    const { data } = await this.client.post(`/analysis/gaps`, {
      session_id: sessionId,
    });
    return data;
  }

  // ============================================================================
  // Health & Status
  // ============================================================================

  async healthCheck(): Promise<HealthStatus> {
    const { data } = await this.client.get<HealthStatus>('/health');
    return data;
  }

  async getStatus() {
    const { data } = await this.client.get('/status');
    return data;
  }
}

// Export singleton instance
export const api = new APIClient();
export default api;
