/**
 * Global State Management with Zustand
 *
 * Lightweight state management for session, papers, and UI state.
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { ResearchSession, Paper, ChatMessage } from '@/types';

interface AppState {
  // Session
  currentSession: ResearchSession | null;
  setCurrentSession: (session: ResearchSession | null) => void;

  // Papers
  papers: Paper[];
  setPapers: (papers: Paper[]) => void;
  updatePaper: (pmid: string, updates: Partial<Paper>) => void;

  // Chat
  chatMessages: ChatMessage[];
  addChatMessage: (message: ChatMessage) => void;
  clearChatMessages: () => void;

  // UI State
  sidebarOpen: boolean;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;

  // Loading
  isLoading: boolean;
  loadingMessage: string | null;
  setLoading: (isLoading: boolean, message?: string) => void;

  // Reset
  reset: () => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Session
      currentSession: null,
      setCurrentSession: (session) => set({ currentSession: session }),

      // Papers
      papers: [],
      setPapers: (papers) => set({ papers }),
      updatePaper: (pmid, updates) =>
        set((state) => ({
          papers: state.papers.map((paper) =>
            paper.pmid === pmid ? { ...paper, ...updates } : paper
          ),
        })),

      // Chat
      chatMessages: [],
      addChatMessage: (message) =>
        set((state) => ({
          chatMessages: [...state.chatMessages, message],
        })),
      clearChatMessages: () => set({ chatMessages: [] }),

      // UI State
      sidebarOpen: true,
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),

      // Loading
      isLoading: false,
      loadingMessage: null,
      setLoading: (isLoading, message) =>
        set({ isLoading, loadingMessage: message || null }),

      // Reset
      reset: () =>
        set({
          currentSession: null,
          papers: [],
          chatMessages: [],
          isLoading: false,
          loadingMessage: null,
        }),
    }),
    {
      name: 'biomedical-analyzer-storage',
      partialize: (state) => ({
        currentSession: state.currentSession,
        sidebarOpen: state.sidebarOpen,
      }),
    }
  )
);
