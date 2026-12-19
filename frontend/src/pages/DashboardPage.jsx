import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  FileCheck2,
  BarChart3,
  Clock,
  ArrowRight,
  Database,
  Loader2,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import StatCard from '../components/ui/StatCard';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import ResumeUpload from '../components/analysis/ResumeUpload';
import JobDescriptionInput, {
  MIN_JD_LENGTH,
} from '../components/analysis/JobDescriptionInput';
import { analyzeResume, fetchAnalysisHistory } from '../services/api';

function formatShortDate(isoDate) {
  if (!isoDate) return '—';
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return '—';
  return parsed.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

/**
 * 2. Dashboard Page
 * Provides the Resume Upload dropzone, Job Description input with validation,
 * Gemini AI analysis submission via POST /api/analyze, and real DB statistics.
 */
export default function DashboardPage({ latestAnalysis, onSaveAnalysis }) {
  const navigate = useNavigate();
  const isMountedRef = useRef(true);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const [resumeFile, setResumeFile] = useState(null);
  const [resumeError, setResumeError] = useState('');
  const [jobRole, setJobRole] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [jdError, setJdError] = useState('');

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [submitSuccess, setSubmitSuccess] = useState('');

  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState('');

  useEffect(() => {
    let cancelled = false;
    async function loadRecent() {
      try {
        const data = await fetchAnalysisHistory();
        if (!cancelled) {
          setHistoryItems(data.items || []);
          setHistoryError('');
        }
      } catch (err) {
        if (!cancelled) {
          setHistoryError(
            err instanceof Error ? err.message : 'Unable to load saved analyses.'
          );
        }
      } finally {
        if (!cancelled) {
          setHistoryLoading(false);
        }
      }
    }
    loadRecent();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleFileChange = (file) => {
    setResumeFile(file);
    setSubmitError('');
    setSubmitSuccess('');
  };

  const handleJdChange = (value) => {
    setJobDescription(value);
    setSubmitError('');
    setSubmitSuccess('');
    if (jdError && value.trim().length >= MIN_JD_LENGTH) {
      setJdError('');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    // Prevent duplicate submissions while a request is already running
    if (isSubmitting) return;

    setSubmitError('');
    setSubmitSuccess('');

    let isValid = true;

    if (!resumeFile) {
      setResumeError('Please upload your resume as a PDF before analyzing.');
      isValid = false;
    }

    const trimmedJd = jobDescription.trim();
    if (!trimmedJd) {
      setJdError('Please paste a job description.');
      isValid = false;
    } else if (trimmedJd.length < MIN_JD_LENGTH) {
      setJdError(
        `Job description must be at least ${MIN_JD_LENGTH} characters (currently ${trimmedJd.length}).`
      );
      isValid = false;
    } else {
      setJdError('');
    }

    if (!isValid) return;

    setIsSubmitting(true);
    try {
      const result = await analyzeResume({
        resumeFile,
        jobDescription: trimmedJd,
        jobRole,
      });

      if (!isMountedRef.current) return;

      onSaveAnalysis({
        ...result,
        fileSize: resumeFile.size,
      });

      setSubmitSuccess(result.message);
      navigate(`/results/${result.id}`);
    } catch (err) {
      if (!isMountedRef.current) return;
      setSubmitError(
        err instanceof Error
          ? err.message
          : 'Failed to analyze resume. Please try again.'
      );
    } finally {
      if (isMountedRef.current) {
        setIsSubmitting(false);
      }
    }
  };

  const totalSaved = historyItems.length;
  const averageScore =
    totalSaved > 0
      ? Math.round(
          historyItems.reduce((sum, item) => sum + item.compatibility_score, 0) /
            totalSaved
        )
      : null;
  const latestScore =
    latestAnalysis?.compatibility?.score ??
    (historyItems[0] ? historyItems[0].compatibility_score : null);
  const latestRole =
    latestAnalysis?.job_role ??
    (historyItems[0] ? historyItems[0].job_role : 'No analyses yet');

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Page Header */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <Badge variant="violet">
              <Sparkles className="h-3 w-3" />
              Resume Compatibility Analyzer
            </Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analyzer Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload your PDF resume and paste a job description for AI-powered skill matching and saved reports.
          </p>
        </div>
        <Link
          to="/history"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-blue-400 hover:text-blue-300"
        >
          View Analysis History
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* Statistics Cards (populated from real database records) */}
      <section className="grid gap-4 sm:grid-cols-3" aria-label="Dashboard statistics">
        <StatCard
          title="Saved Analyses"
          value={historyLoading ? '...' : String(totalSaved)}
          subtitle="Persisted in database"
          icon={FileCheck2}
          accent="blue"
        />
        <StatCard
          title="Average Compatibility"
          value={
            historyLoading
              ? '...'
              : averageScore !== null
              ? `${averageScore}%`
              : '—'
          }
          subtitle="Across saved analyses"
          icon={BarChart3}
          accent="violet"
        />
        <StatCard
          title="Latest Compatibility"
          value={latestScore !== null ? `${latestScore}%` : '—'}
          subtitle={latestRole}
          icon={Clock}
          accent="slate"
        />
      </section>

      {/* Main Analyzer Form + Recent Analyses */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Upload & JD Form (2 columns) */}
        <Card className="lg:col-span-2">
          <div className="mb-6 flex items-center justify-between gap-2 border-b border-slate-800 pb-4">
            <div>
              <h2 className="text-lg font-semibold text-white">
                New Compatibility Analysis
              </h2>
              <p className="text-xs text-slate-400">
                Both a valid PDF resume and a job description are required.
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit} noValidate className="space-y-6">
            <ResumeUpload
              file={resumeFile}
              onFileChange={handleFileChange}
              error={resumeError}
              onError={setResumeError}
              disabled={isSubmitting}
            />

            <JobDescriptionInput
              jobRole={jobRole}
              onJobRoleChange={setJobRole}
              jobDescription={jobDescription}
              onJobDescriptionChange={handleJdChange}
              error={jdError}
              disabled={isSubmitting}
            />

            {submitError && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                <span>{submitError}</span>
              </div>
            )}

            {submitSuccess && (
              <div
                role="status"
                className="flex items-start gap-2.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-300"
              >
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span>{submitSuccess}</span>
              </div>
            )}

            <div className="flex flex-col gap-3 border-t border-slate-800 pt-5 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-slate-400">
                Reports are saved to history; uploaded PDFs are never stored.
              </p>
              <Button type="submit" size="lg" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analyzing your resume with Gemini AI...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Analyze Compatibility
                  </>
                )}
              </Button>
            </div>
          </form>
        </Card>

        {/* Recent Analyses (1 column) */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="mb-5 flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="text-lg font-semibold text-white">
                Recent Analyses
              </h2>
              <Link
                to="/history"
                className="text-xs font-medium text-blue-400 hover:text-blue-300"
              >
                See all
              </Link>
            </div>

            {historyLoading ? (
              <div className="flex items-center justify-center gap-2 py-12 text-xs text-slate-400">
                <Loader2 className="h-4 w-4 animate-spin text-blue-400" />
                Loading recent analyses...
              </div>
            ) : historyError ? (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300">
                {historyError}
              </div>
            ) : historyItems.length === 0 ? (
              <EmptyState
                icon={Database}
                title="No saved analyses yet"
                badge="Ready to Save"
                description="Run your first analysis on the left and it will automatically be saved to your history."
              />
            ) : (
              <div className="space-y-3">
                {historyItems.slice(0, 3).map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-slate-800 bg-slate-900/60 p-3.5 transition-colors hover:border-slate-700"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-semibold text-white">
                        {item.job_role}
                      </p>
                      <Badge
                        variant={
                          item.compatibility_score >= 75
                            ? 'emerald'
                            : item.compatibility_score >= 50
                            ? 'blue'
                            : 'amber'
                        }
                      >
                        {item.compatibility_score}%
                      </Badge>
                    </div>
                    <p className="mt-1 truncate text-xs text-slate-400">
                      {item.resume_filename} &bull; {formatShortDate(item.created_at)}
                    </p>
                    <Link
                      to={`/results/${item.id}`}
                      className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-blue-400 hover:text-blue-300"
                    >
                      View Report
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>

          <p className="mt-5 text-[11px] leading-relaxed text-slate-500">
            All completed analyses persist in the backend database across reloads.
          </p>
        </Card>
      </div>
    </div>
  );
}
