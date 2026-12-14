import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';
import LandingPage from './pages/LandingPage';
import DashboardPage from './pages/DashboardPage';
import ResultsPage from './pages/ResultsPage';
import HistoryPage from './pages/HistoryPage';

/**
 * Root application component defining routes for all CareerMatch AI pages.
 */
export default function App() {
  // Holds the most recently generated analysis for instant display after /api/analyze
  const [latestAnalysis, setLatestAnalysis] = useState(null);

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
                onSaveAnalysis={setLatestAnalysis}
              />
            }
          />
          <Route
            path="/results"
            element={<ResultsPage latestAnalysis={latestAnalysis} />}
          />
          <Route
            path="/results/:analysisId"
            element={<ResultsPage latestAnalysis={latestAnalysis} />}
          />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}
