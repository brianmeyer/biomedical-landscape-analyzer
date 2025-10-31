/**
 * Main App Component
 *
 * Sets up routing, providers, and global layout.
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from '@/components/Layout';
import Welcome from '@/pages/Welcome';
import Research from '@/pages/Research';
import Search from '@/pages/Search';
import Results from '@/pages/Results';
import NotFound from '@/pages/NotFound';

// Create React Query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          {/* Welcome page - no layout */}
          <Route path="/" element={<Welcome />} />

          {/* App pages - with layout */}
          <Route element={<Layout />}>
            <Route path="/research" element={<Research />} />
            <Route path="/search" element={<Search />} />
            <Route path="/results" element={<Results />} />
          </Route>

          {/* 404 */}
          <Route path="/404" element={<NotFound />} />
          <Route path="*" element={<Navigate to="/404" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
