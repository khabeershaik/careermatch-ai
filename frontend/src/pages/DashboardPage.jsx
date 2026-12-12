import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  FileCheck2,
  BarChart3,
  Clock,
  ArrowRight,
  Database,
} from 'lucide-react';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import StatCard from '../components/ui/StatCard';
import PlaceholderBanner from '../components/ui/PlaceholderBanner';
import EmptyState from '../components/ui/EmptyState';
import ResumeUpload from '../components/analysis/ResumeUpload';
import JobDescriptionInput, {
  MIN_JD_LENGTH,
} from '../components/analysis/JobDescriptionInput';

/**
 * 2. Dashboard Page
 * Provides the Resume Upload dropzone, Job Description input with validation,
 * Statistics cards, and Recent Analyses placeholder section.
 */
export default function DashboardPage({ latestSubmission, onSaveSubmission }) {
  const navigate = useNavigate();

  const [resumeFile, setResumeFile] = useState(null);
  const [resumeError, setResumeError] = useState('');
  const [jobRole, setJobRole] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [jdError, setJdError] = useState('');

  const handleJdChange = (value) => {
    setJobDescription(value);
    if (jdError && value.trim().length >= MIN_JD_LENGTH) {
      setJdError('');
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();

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

    // Store only real metadata entered by the user (no fake AI scores)
    onSaveSubmission({
      fileName: resumeFile.name,
      fileSize: resumeFile.size,
      jobRole: jobRole.trim() || 'Unspecified Role',
      jobDescriptionLength: trimmedJd.length,
      jobDescriptionPreview:
        trimmedJd.length > 220 ? `${trimmedJd.slice(0, 220)}...` : trimmedJd,
      submittedAt: new Date().toLocaleString(),
    });

    navigate('/results');
  };

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Page Header */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analyzer Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload your PDF resume and paste a job description to prepare an analysis.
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

      {/* Phase 1 Status Notice */}
      <PlaceholderBanner
        title="Backend & Gemini AI Integration Pending"
        description="Input validation and PDF upload selection work locally in the browser. Clicking Analyze validates your inputs and opens the Analysis Results preview—real AI scoring will be enabled once the FastAPI + Gemini backend is connected."
      />

      {/* Statistics Cards */}
      <section className="grid gap-4 sm:grid-cols-3" aria-label="Dashboard statistics">
        <StatCard
          title="Analyses Completed"
          value="0"
          subtitle="Stored in database"
          icon={FileCheck2}
          statusLabel="Awaiting Backend"
          accent="blue"
        />
        <StatCard
          title="Average Match Score"
          value="—"
          subtitle="Across saved runs"
          icon={BarChart3}
          statusLabel="Awaiting Gemini"
          accent="violet"
        />
        <StatCard
          title="Drafts Validated"
          value={latestSubmission ? '1' : '0'}
          subtitle="Current browser session"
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
              onFileChange={setResumeFile}
              error={resumeError}
              onError={setResumeError}
            />

            <JobDescriptionInput
              jobRole={jobRole}
              onJobRoleChange={setJobRole}
              jobDescription={jobDescription}
              onJobDescriptionChange={handleJdChange}
              error={jdError}
            />

            <div className="flex flex-col gap-3 border-t border-slate-800 pt-5 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-slate-400">
                Your files stay local during Phase 1 UI testing.
              </p>
              <Button type="submit" size="lg">
                <Sparkles className="h-4 w-4" />
                Analyze Compatibility
              </Button>
            </div>
          </form>
        </Card>

        {/* Recent Analyses Placeholder (1 column) */}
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

            <EmptyState
              icon={Database}
              title="No saved analyses yet"
              badge="Awaiting SQLite / Supabase"
              description="Once backend persistence is connected in the next phase, your recent resume evaluations and scores will appear here."
            />
          </div>

          {latestSubmission && (
            <div className="mt-5 rounded-xl border border-blue-500/25 bg-blue-500/5 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-blue-300">
                Latest Validated Draft
              </p>
              <p className="mt-1 truncate text-sm font-medium text-white">
                {latestSubmission.jobRole}
              </p>
              <p className="mt-0.5 truncate text-xs text-slate-400">
                Resume: {latestSubmission.fileName}
              </p>
              <Link
                to="/results"
                className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-blue-400 hover:text-blue-300"
              >
                Open Results Preview
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
