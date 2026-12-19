import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { useAuth } from './context/useAuth';
import ProtectedRoute from './components/auth/ProtectedRoute';
import AppLayout from './components/layout/AppLayout';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import SignupPage from './pages/SignupPage';
import DashboardPage from './pages/DashboardPage';
import ResultsPage from './pages/ResultsPage';
import HistoryPage from './pages/HistoryPage';
import {
  clearDeletedAnalysis,
  createScopedAnalysis,
  getScopedAnalysis,
} from './utils/latestAnalysis';

function UserScopedRoutes({ userId }) {
  const [scopedLatestAnalysis, setScopedLatestAnalysis] = useState(null);
  const latestAnalysis = getScopedAnalysis(scopedLatestAnalysis, userId);

  const handleSaveAnalysis = (analysis) => {
    setScopedLatestAnalysis(createScopedAnalysis(userId, analysis));
  };

  const handleDeleteAnalysis = (deletedId) => {
    setScopedLatestAnalysis((prev) => clearDeletedAnalysis(prev, deletedId));
  };

  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage
              latestAnalysis={latestAnalysis}
              onSaveAnalysis={handleSaveAnalysis}
            />
          </ProtectedRoute>
        }
      />
      <Route
        path="/results"
        element={
          <ProtectedRoute>
            <ResultsPage latestAnalysis={latestAnalysis} />
          </ProtectedRoute>
        }
      />
      <Route
        path="/results/:analysisId"
        element={
          <ProtectedRoute>
            <ResultsPage latestAnalysis={latestAnalysis} />
          </ProtectedRoute>
        }
      />
      <Route
        path="/history"
        element={
          <ProtectedRoute>
            <HistoryPage onDeleteAnalysis={handleDeleteAnalysis} />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

function AppRoutes() {
  const { user } = useAuth();
  const currentUserId = user?.id ?? null;

  return (
    <AppLayout>
      <UserScopedRoutes key={currentUserId || 'anon'} userId={currentUserId} />
    </AppLayout>
  );
}

/**
 * Root application component defining public and protected CareerMatch AI routes.
 */
export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
