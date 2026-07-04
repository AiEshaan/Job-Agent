import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Suspense, lazy } from 'react';
import { Layout } from './components/Layout';
import { ErrorBoundary } from './components/ErrorBoundary';
import { LoginPage } from './pages/Login';
import { RegisterPage } from './pages/Register';
import { VerifyPage } from './pages/Verify';
import { isAuthenticated, setQueryClient } from './api/client';

const DashboardPage = lazy(() => import('./pages/Dashboard').then(m => ({ default: m.DashboardPage })));
const JobsPage = lazy(() => import('./pages/Jobs').then(m => ({ default: m.JobsPage })));
const ApplicationsPage = lazy(() => import('./pages/Applications').then(m => ({ default: m.ApplicationsPage })));
const ContactsPage = lazy(() => import('./pages/Contacts').then(m => ({ default: m.ContactsPage })));
const ATSScorerPage = lazy(() => import('./pages/ATSScorer').then(m => ({ default: m.ATSScorerPage })));
const CoverLetterPage = lazy(() => import('./pages/CoverLetter').then(m => ({ default: m.CoverLetterPage })));
const SettingsPage = lazy(() => import('./pages/Settings').then(m => ({ default: m.SettingsPage })));
const FollowUpPage = lazy(() => import('./pages/FollowUp').then(m => ({ default: m.FollowUpPage })));
const ColdEmailPage = lazy(() => import('./pages/ColdEmail').then(m => ({ default: m.ColdEmailPage })));
const AutoApplyPage = lazy(() => import('./pages/AutoApply').then(m => ({ default: m.AutoApplyPage })));
const ProfilePage = lazy(() => import('./pages/Profile').then(m => ({ default: m.ProfilePage })));
const EmailHistoryPage = lazy(() => import('./pages/EmailHistory').then(m => ({ default: m.EmailHistoryPage })));
const RecruiterFinderPage = lazy(() => import('./pages/RecruiterFinder').then(m => ({ default: m.RecruiterFinderPage })));

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 2, staleTime: 30000 } },
});
setQueryClient(queryClient);

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center py-16">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout>
          <ErrorBoundary>
            <Suspense fallback={<LoadingSpinner />}>
              <Routes>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/verify/:token" element={<VerifyPage />} />
                <Route path="/" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
                <Route path="/jobs" element={<ProtectedRoute><JobsPage /></ProtectedRoute>} />
                <Route path="/applications" element={<ProtectedRoute><ApplicationsPage /></ProtectedRoute>} />
                <Route path="/contacts" element={<ProtectedRoute><ContactsPage /></ProtectedRoute>} />
                <Route path="/ats-scorer" element={<ProtectedRoute><ATSScorerPage /></ProtectedRoute>} />
                <Route path="/cover-letter" element={<ProtectedRoute><CoverLetterPage /></ProtectedRoute>} />
                <Route path="/follow-up" element={<ProtectedRoute><FollowUpPage /></ProtectedRoute>} />
                <Route path="/cold-email" element={<ProtectedRoute><ColdEmailPage /></ProtectedRoute>} />
                <Route path="/auto-apply" element={<ProtectedRoute><AutoApplyPage /></ProtectedRoute>} />
                <Route path="/email-history" element={<ProtectedRoute><EmailHistoryPage /></ProtectedRoute>} />
                <Route path="/recruiter-finder" element={<ProtectedRoute><RecruiterFinderPage /></ProtectedRoute>} />
                <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
                <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
                <Route path="*" element={<NotFound />} />
              </Routes>
            </Suspense>
          </ErrorBoundary>
        </Layout>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;

function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center py-16">
      <h1 className="text-6xl font-bold text-gray-200 mb-4">404</h1>
      <p className="text-gray-500 mb-6">Page not found</p>
      <a href="/" className="text-blue-600 hover:underline text-sm">Go to Dashboard</a>
    </div>
  );
}
