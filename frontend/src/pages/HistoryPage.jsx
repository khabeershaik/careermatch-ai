import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, History, PlusCircle, Database } from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import PlaceholderBanner from '../components/ui/PlaceholderBanner';
import EmptyState from '../components/ui/EmptyState';

/**
 * 4. Analysis History Page
 * Displays previous analysis records (date, job role, compatibility score)
 * with a clearly labelled placeholder state until SQLite/Supabase persistence is built.
 */
export default function HistoryPage() {
  const [searchQuery, setSearchQuery] = useState('');

  // Phase 1: No backend records yet (Rule 8: do not fabricate fake history records)
  const records = [];

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analysis History
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Review past resume comparisons, target roles, and compatibility scores.
          </p>
        </div>

        <Link to="/dashboard">
          <Button>
            <PlusCircle className="h-4 w-4" />
            New Analysis
          </Button>
        </Link>
      </div>

      {/* Phase 1 Status Notice */}
      <PlaceholderBanner
        title="Database Persistence Not Connected Yet"
        description="Previous analysis records will be loaded from SQLite in local development and Supabase PostgreSQL in production during the backend phase."
        badge="Awaiting Database"
      />

      {/* Search / Filter Bar */}
      <Card padding="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter history by job role..."
              className="w-full rounded-xl border border-slate-700/90 bg-slate-900/60 py-2 pl-10 pr-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <History className="h-4 w-4 text-slate-500" />
            <span>{records.length} saved analyses</span>
          </div>
        </div>
      </Card>

      {/* History Table Shell */}
      <Card padding="p-0" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-900/70 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-6 py-3.5 font-medium">Date</th>
                <th className="px-6 py-3.5 font-medium">Job Role</th>
                <th className="px-6 py-3.5 font-medium">Resume File</th>
                <th className="px-6 py-3.5 font-medium">Compatibility Score</th>
                <th className="px-6 py-3.5 font-medium text-right">Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td colSpan={5} className="p-6">
                  <EmptyState
                    icon={Database}
                    title={
                      searchQuery.trim()
                        ? `No records matching "${searchQuery}"`
                        : 'No analysis history recorded yet'
                    }
                    badge="Awaiting SQLite / Supabase"
                    description="Once you run analyses with the FastAPI backend connected, each record will show its timestamp, target job role, resume filename, and compatibility score."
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
            </tbody>
          </table>
        </div>
      </Card>

      <div className="flex items-center justify-end gap-2 text-xs text-slate-500">
        <Badge variant="neutral">Phase 1 Table Schema Ready</Badge>
      </div>
    </div>
  );
}
