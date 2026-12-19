import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  History,
  PlusCircle,
  Database,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Eye,
  Trash2,
} from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import { deleteAnalysisById, fetchAnalysisHistory } from '../services/api';

function formatDate(isoDate) {
  if (!isoDate) return '—';
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return '—';
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function getScoreBadgeVariant(score) {
  if (score >= 75) return 'emerald';
  if (score >= 50) return 'blue';
  return 'amber';
}

/**
 * 4. Analysis History Page
 * Fetches persisted analyses from GET /api/history, supports search filtering,
 * viewing full reports (/results/:id), and deleting records with confirmation.
 */
export default function HistoryPage({ onDeleteAnalysis }) {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const [pendingDelete, setPendingDelete] = useState(null);
  const [deletingId, setDeletingId] = useState('');

  const refreshHistory = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchAnalysisHistory();
      setRecords(data.items || []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to load analysis history from backend.'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    async function loadInitial() {
      try {
        const data = await fetchAnalysisHistory();
        if (!cancelled) {
          setRecords(data.items || []);
          setError('');
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'Failed to load analysis history from backend.'
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    loadInitial();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleConfirmDelete = async () => {
    if (!pendingDelete || deletingId) return;
    const targetId = pendingDelete.id;
    setDeletingId(targetId);
    setError('');
    setSuccessMessage('');

    try {
      const res = await deleteAnalysisById(targetId);
      setRecords((prev) => prev.filter((item) => item.id !== targetId));
      onDeleteAnalysis?.(targetId);
      setSuccessMessage(res.message || 'Analysis record deleted.');
      setPendingDelete(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to delete the analysis record.'
      );
      setPendingDelete(null);
    } finally {
      setDeletingId('');
    }
  };

  const query = searchQuery.trim().toLowerCase();
  const filteredRecords = query
    ? records.filter(
        (item) =>
          item.job_role.toLowerCase().includes(query) ||
          item.resume_filename.toLowerCase().includes(query)
      )
    : records;

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analysis History
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Review saved resume comparisons, open full reports, or remove old records.
          </p>
        </div>

        <Link to="/dashboard">
          <Button>
            <PlusCircle className="h-4 w-4" />
            New Analysis
          </Button>
        </Link>
      </div>

      {/* Feedback Alerts */}
      {error && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
          <Button variant="ghost" size="sm" onClick={refreshHistory}>
            Retry
          </Button>
        </div>
      )}

      {successMessage && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-300"
        >
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>{successMessage}</span>
        </div>
      )}

      {/* Search / Filter Bar */}
      <Card padding="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter by job role or resume filename..."
              className="w-full rounded-xl border border-slate-700/90 bg-slate-900/60 py-2 pl-10 pr-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <History className="h-4 w-4 text-slate-500" />
            <span>
              {filteredRecords.length}{' '}
              {filteredRecords.length === 1 ? 'saved analysis' : 'saved analyses'}
            </span>
          </div>
        </div>
      </Card>

      {/* History Table */}
      <Card padding="p-0" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-900/70 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-6 py-3.5 font-medium">Date</th>
                <th className="px-6 py-3.5 font-medium">Job Role</th>
                <th className="px-6 py-3.5 font-medium">Resume File</th>
                <th className="px-6 py-3.5 font-medium">Compatibility Score</th>
                <th className="px-6 py-3.5 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-12 text-center">
                    <div className="inline-flex items-center gap-2 text-sm text-slate-400">
                      <Loader2 className="h-4 w-4 animate-spin text-blue-400" />
                      Loading saved analyses...
                    </div>
                  </td>
                </tr>
              ) : filteredRecords.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-6">
                    <EmptyState
                      icon={Database}
                      title={
                        query
                          ? `No records matching "${searchQuery}"`
                          : 'No analysis history recorded yet'
                      }
                      badge={query ? 'No Matches' : 'Empty History'}
                      description={
                        query
                          ? 'Try clearing your search filter to see all saved analyses.'
                          : 'Run a resume analysis on the Dashboard and it will be saved here automatically.'
                      }
                      action={
                        <Link to="/dashboard">
                          <Button variant="secondary" size="sm">
                            Go to Analyzer Dashboard
                          </Button>
                        </Link>
                      }
                    />
                  </td>
                </tr>
              ) : (
                filteredRecords.map((item) => (
                  <tr
                    key={item.id}
                    className="transition-colors hover:bg-slate-900/40"
                  >
                    <td className="whitespace-nowrap px-6 py-4 text-xs text-slate-400">
                      {formatDate(item.created_at)}
                    </td>
                    <td className="px-6 py-4 font-medium text-white">
                      {item.job_role}
                    </td>
                    <td className="max-w-[220px] truncate px-6 py-4 text-xs text-slate-300">
                      {item.resume_filename}
                    </td>
                    <td className="whitespace-nowrap px-6 py-4">
                      <Badge variant={getScoreBadgeVariant(item.compatibility_score)}>
                        {item.compatibility_score}%
                      </Badge>
                    </td>
                    <td className="whitespace-nowrap px-6 py-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Link to={`/results/${item.id}`}>
                          <Button variant="secondary" size="sm">
                            <Eye className="h-3.5 w-3.5" />
                            View Report
                          </Button>
                        </Link>
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={deletingId === item.id}
                          onClick={() => setPendingDelete(item)}
                          className="text-rose-400 hover:bg-rose-500/10 hover:text-rose-300"
                          aria-label={`Delete analysis for ${item.job_role}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Delete Confirmation Modal */}
      {pendingDelete && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 backdrop-blur-sm"
        >
          <Card className="w-full max-w-md border-slate-700 bg-[#0d1322] p-6">
            <h2 id="delete-modal-title" className="text-base font-semibold text-white">
              Delete saved analysis?
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-slate-400">
              Are you sure you want to permanently delete the report for{' '}
              <span className="font-medium text-slate-200">
                {pendingDelete.job_role}
              </span>{' '}
              ({pendingDelete.resume_filename})? This action cannot be undone.
            </p>
            <div className="mt-6 flex items-center justify-end gap-3">
              <Button
                variant="secondary"
                size="sm"
                disabled={Boolean(deletingId)}
                onClick={() => setPendingDelete(null)}
              >
                Cancel
              </Button>
              <Button
                size="sm"
                disabled={Boolean(deletingId)}
                onClick={handleConfirmDelete}
                className="bg-rose-600 from-rose-600 to-rose-600 hover:from-rose-500 hover:to-rose-500"
              >
                {deletingId ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Deleting...
                  </>
                ) : (
                  'Delete Report'
                )}
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
