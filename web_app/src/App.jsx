import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { AuthProvider } from './store/AuthContext';
import { AppProvider } from './store/AppContext';
import { AdminLayout } from './components/layout/AdminLayout';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { LoginPage } from './features/auth/LoginPage';
import {
  ForbiddenPage,
  NotFoundPage,
  UnauthorizedPage,
} from './features/auth/StatusPages';
import { DashboardPage } from './features/dashboard/DashboardPage';
import { UsersPage } from './features/users/UsersPage';
import { BusinessProjectsPage } from './features/projects/BusinessProjectsPage';
import { AiBusinessIdeasPage } from './features/ideas/AiBusinessIdeasPage';
import { ProviderStoresPage } from './features/providers/ProviderStoresPage';
import { MarketplacePage } from './features/marketplace/MarketplacePage';
import { QuotationsPage } from './features/quotations/QuotationsPage';
import { MarketBenchmarksPage } from './features/benchmarks/MarketBenchmarksPage';
import { AiReportsPage } from './features/reports/AiReportsPage';
import { SettingsPage } from './features/settings/SettingsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30000,
      refetchOnWindowFocus: false,
    },
  },
});

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/admin/dashboard" replace />} />
      <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
      <Route path="/admin/login" element={<LoginPage />} />
      <Route path="/admin/unauthorized" element={<UnauthorizedPage />} />
      <Route path="/admin/forbidden" element={<ForbiddenPage />} />

      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="users" element={<UsersPage />} />
        <Route path="business-projects" element={<BusinessProjectsPage />} />
        <Route path="ai-business-ideas" element={<AiBusinessIdeasPage />} />
        <Route path="provider-stores" element={<ProviderStoresPage />} />
        <Route path="marketplace" element={<MarketplacePage />} />
        <Route path="quotations" element={<QuotationsPage />} />
        <Route path="market-benchmarks" element={<MarketBenchmarksPage />} />
        <Route path="ai-reports" element={<AiReportsPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AppProvider>
          <BrowserRouter>
            <AppRoutes />
            <Toaster position="top-right" richColors closeButton />
          </BrowserRouter>
        </AppProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}
