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
  // Stores only the real metadata of the user's latest validated draft in Phase 1
  const [latestSubmission, setLatestSubmission] = useState(null);

  return (
    <BrowserRouter>
      <AppLayout>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route
            path="/dashboard"
            element={
              <DashboardPage
                latestSubmission={latestSubmission}
                onSaveSubmission={setLatestSubmission}
              />
            }
          />
          <Route
            path="/results"
            element={<ResultsPage latestSubmission={latestSubmission} />}
          />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}
