import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { useAuth } from '../../context/useAuth';
import Card from '../ui/Card';

/**
 * Guards authenticated routes (/dashboard, /results, /history).
 * Preserves the requested location in router state so login redirects back cleanly.
 */
export default function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6">
        <Card className="flex flex-col items-center justify-center gap-3 p-12 text-center">
          <Loader2 className="h-7 w-7 animate-spin text-blue-400" />
          <p className="text-sm font-medium text-slate-200">
            Checking your session...
          </p>
        </Card>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
