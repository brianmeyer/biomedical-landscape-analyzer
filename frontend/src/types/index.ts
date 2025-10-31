/**
 * Type definitions for Biomedical Landscape Analyzer
 */

// Research Session Types
export interface ResearchSession {
  session_id: string;
  title: string;
  description: string;
  created_at: string;
  updated_at: string;
  workflow_stage: WorkflowStage;
  workflow_status: WorkflowStatus;
  research_requirements?: ResearchRequirements;
  papers_included?: number;
  papers_excluded?: number;
}

export type WorkflowStage =
  | 'initialization'
  | 'requirements_gathering'
  | 'literature_search'
  | 'landscape_analysis'
  | 'data_processing'
  | 'synthesis'
  | 'completed';

export interface WorkflowStatus {
  current_stage: WorkflowStage;
  total_papers: number;
  papers_included: number;
  papers_excluded: number;
  completed_analyses: string[];
  last_updated: string;
}

// PICO Framework Types
export interface ResearchRequirements {
  research_question: string;
  population: string;
  intervention: string;
  comparison?: string;
  outcome: string;
  study_types?: string[];
  inclusion_criteria?: string[];
  exclusion_criteria?: string[];
  keywords?: string[];
  mesh_terms?: string[];
  date_range?: DateRange;
  additional_context?: string;
}

export interface DateRange {
  from?: string;
  to?: string;
}

// Expert Advisory Types
export interface RefinementRequest {
  research_question?: string;
  population?: string;
  intervention?: string;
  comparison?: string;
  outcome?: string;
  additional_context?: string;
  user_response?: string;
}

export interface RefinementResponse {
  expert_analysis: string;
  recommendations: string[];
  refined_requirements?: ResearchRequirements;
  conversation_complete: boolean;
  next_steps?: string[];
}

// Search Types
export interface SearchCriteria {
  keywords: string[];
  mesh_terms?: string[];
  study_types?: StudyType[];
  date_range?: DateRange;
  max_results?: number;
  authors?: string[];
  journals?: string[];
}

export type StudyType =
  | 'clinical_trial'
  | 'review'
  | 'meta_analysis'
  | 'systematic_review'
  | 'observational'
  | 'case_report';

export interface Paper {
  pmid: string;
  title: string;
  abstract: string;
  authors: string[];
  journal: string;
  publication_date: string;
  doi?: string;
  study_type?: string;
  inclusion_decision?: InclusionDecision;
  inclusion_reason?: string;
  tags?: string[];
  notes?: string;
}

export type InclusionDecision = 'included' | 'excluded' | 'pending' | 'maybe';

// Chat Types
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  agent_type?: string;
  session_id?: string;
}

export interface ChatRequest {
  message: string;
  context?: Record<string, unknown>;
}

export interface ChatResponse {
  response: string;
  agent_type?: string;
  suggestions?: string[];
}

// Analysis Types
export interface LandscapeAnalysis {
  clusters: Cluster[];
  trends: Trend[];
  gaps: ResearchGap[];
  summary: string;
  visualizations?: VisualizationData[];
}

export interface Cluster {
  id: string;
  name: string;
  papers: string[]; // PMIDs
  keywords: string[];
  size: number;
  centroid?: number[];
}

export interface Trend {
  topic: string;
  papers_count: number;
  growth_rate: number;
  time_series: TimeSeriesPoint[];
}

export interface TimeSeriesPoint {
  date: string;
  value: number;
}

export interface ResearchGap {
  description: string;
  evidence: string[];
  priority: 'high' | 'medium' | 'low';
}

export interface VisualizationData {
  type: 'scatter' | 'bar' | 'line' | 'network';
  data: unknown;
  config?: Record<string, unknown>;
}

// API Response Types
export interface APIResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

// UI State Types
export interface LoadingState {
  isLoading: boolean;
  message?: string;
}

export interface ErrorState {
  hasError: boolean;
  message?: string;
  details?: string;
}

// Form Types
export interface SessionFormData {
  title: string;
  description: string;
  research_question?: string;
}

export interface ResearchFormData extends RefinementRequest {
  use_expert_advisory: boolean;
}

// Navigation Types
export interface NavItem {
  label: string;
  path: string;
  icon?: React.ReactNode;
  badge?: string | number;
}

// Health Check Types
export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'unhealthy';
  api_connected: boolean;
  database_connected: boolean;
  services: ServiceStatus[];
}

export interface ServiceStatus {
  name: string;
  status: 'up' | 'down';
  response_time?: number;
}
