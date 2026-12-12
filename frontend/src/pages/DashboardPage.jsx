import React, { useState } from 'react';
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
import PlaceholderBanner from '../components/ui/PlaceholderBanner';
import EmptyState from '../components/ui/EmptyState';
import ResumeUpload from '../components/analysis/ResumeUpload';
import JobDescriptionInput, {
  MIN_JD_LENGTH,
} from '../components/analysis/JobDescriptionInput';
import { previewResumeAnalysis } from '../services/api';

/**
 * 2. Dashboard Page
 * Provides the Resume Upload dropzone, Job Description input with validation,
 * backend PDF extraction submission, Statistics cards, and Recent Analyses placeholder.
 */
export default function DashboardPage({ latestSubmission, onSaveSubmission }) {
  const navigate = useNavigate();

  const [resumeFile, setResumeFile] = useState(null);
  const [resumeError, setResumeError] = useState('');
  const [jobRole, setJobRole] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [jdError, setJdError] = useState('');

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [submitSuccess, setSubmitSuccess] = useState('');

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
      const result = await previewResumeAnalysis({
        resumeFile,
        jobDescription: trimmedJd,
        jobRole,
      });

      onSaveSubmission({
        fileName: result.resume_filename,
        fileSize: resumeFile.size,
        resumeText: result.resume_text,
        resumeCharCount: result.resume_char_count,
        jobRole: result.job_role,
        jobDescriptionLength: result.job_description_char_count,
        jobDescriptionPreview:
          trimmedJd.length > 220 ? `${trimmedJd.slice(0, 220)}...` : trimmedJd,
        backendMessage: result.message,
        submittedAt: new Date().toLocaleString(),
      });

      setSubmitSuccess(result.message);
      navigate('/results');
    } catch (err) {
      setSubmitError(
        err instanceof Error
          ? err.message
          : 'Failed to analyze resume. Please try again.'
      );
    } finally {
      setIsSubmitting(false);
    }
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
            Upload your PDF resume and paste a job description to extract text and validate inputs.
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

      {/* Phase 2 Status Notice */}
      <PlaceholderBanner
        title="Phase 2 Connected — FastAPI PDF Extraction Active"
        description="Uploading your resume and clicking Analyze Compatibility now sends your PDF and job description to the FastAPI backend for validation and PyMuPDF text extraction. Gemini AI scoring will be added in Phase 3."
        badge="Phase 2 Backend Ready"
      />

      {/* Statistics Cards */}
      <section className="grid gap-4 sm:grid-cols-3" aria-label="Dashboard statistics">
        <StatCard
          title="Analyses Completed"
          value="0"
          subtitle="Stored in database"
          icon={FileCheck2}
          statusLabel="Awaiting Database"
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
          title="Extracted Previews"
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
                Resumes are processed in memory and not stored permanently.
              </p>
              <Button type="submit" size="lg" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Extracting Resume...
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
              description="Once database persistence is connected in a later phase, your saved resume evaluations and scores will appear here."
            />
          </div>

          {latestSubmission && (
            <div className="mt-5 rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                Latest Extracted Resume
              </p>
              <p className="mt-1 truncate text-sm font-medium text-white">
                {latestSubmission.jobRole}
              </p>
              <p className="mt-0.5 truncate text-xs text-slate-400">
                {latestSubmission.fileName} &bull;{' '}
                {latestSubmission.resumeCharCount.toLocaleString()} chars extracted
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
