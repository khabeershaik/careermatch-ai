import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';
import LandingPage from './pages/LandingPage';
import DashboardPage from './pages/DashboardPage';
import ResultsPage from './pages/ResultsPage';
import HistoryPage from './pages/HistoryPage';

/**
 * Root application component defining routes for all four CareerMatch AI pages.
 */
export default function App() {
  // Stores the latest real analysis result from the backend in this browser session
  const [latestAnalysis, setLatestAnalysis] = useState(null);
  const [sessionCount, setSessionCount] = useState(0);

  const handleSaveAnalysis = (analysis) => {
    setLatestAnalysis(analysis);
    setSessionCount((count) => count + 1);
  };

  return (
    <BrowserRouter>
      <AppLayout>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route
            path="/dashboard"
            element={
              <DashboardPage
                latestAnalysis={latestAnalysis}
                sessionCount={sessionCount}
                onSaveAnalysis={handleSaveAnalysis}
              />
            }
          />
          <Route
            path="/results"
            element={<ResultsPage latestAnalysis={latestAnalysis} />}
          />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}
