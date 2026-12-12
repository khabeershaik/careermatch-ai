import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Hash,
  Sparkles,
  Wrench,
  FileText,
  BarChart3,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';
import PlaceholderBanner from '../components/ui/PlaceholderBanner';
import EmptyState from '../components/ui/EmptyState';

// Baseline empty structure for Recharts so the chart layout is ready without fake AI numbers
const placeholderChartData = [
  { category: 'Technical Skills', score: 0 },
  { category: 'Experience', score: 0 },
  { category: 'Keywords', score: 0 },
  { category: 'Role Fit', score: 0 },
];

/**
 * 3. Analysis Results Page
 * Displays the structured layout for Compatibility Score, Matching/Missing Skills,
 * Keyword Analysis, AI Recommendations, and Improvement Suggestions using clearly
 * labelled placeholder states awaiting FastAPI + Gemini integration.
 */
export default function ResultsPage({ latestSubmission }) {
  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            to="/dashboard"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-slate-200"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analysis Results
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Structured breakdown of resume compatibility, skill gaps, and AI guidance.
          </p>
        </div>

        <Link to="/dashboard">
          <Button variant="secondary">Upload Another Resume</Button>
        </Link>
      </div>

      {/* Phase 2 Disclaimer Banner */}
      <PlaceholderBanner
        title="Resume Extraction Active — AI Scoring Coming in Phase 3"
        description="Your uploaded PDF is now validated and extracted by the FastAPI + PyMuPDF backend. Compatibility scores, skill matching, and Gemini AI recommendations remain placeholders until Phase 3."
        badge="Awaiting Gemini API"
      />

      {/* Extracted Resume & Validated Backend Summary */}
      {latestSubmission && (
        <Card className="border-emerald-500/25 bg-emerald-500/5 space-y-4">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex items-start gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400">
                <FileText className="h-5 w-5" />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-sm font-semibold text-white">
                    {latestSubmission.backendMessage || 'Extracted Resume Ready for AI Analysis'}
                  </h2>
                  <Badge variant="emerald">Backend Verified</Badge>
                </div>
                <p className="mt-1 text-xs text-slate-300">
                  <span className="text-slate-400">Target Role:</span>{' '}
                  {latestSubmission.jobRole} &bull;{' '}
                  <span className="text-slate-400">Resume:</span>{' '}
                  {latestSubmission.fileName} (
                  {(latestSubmission.fileSize / 1024).toFixed(1)} KB) &bull;{' '}
                  <span className="text-slate-400">Extracted:</span>{' '}
                  {latestSubmission.resumeCharCount?.toLocaleString() ?? 0} chars &bull;{' '}
                  <span className="text-slate-400">JD:</span>{' '}
                  {latestSubmission.jobDescriptionLength?.toLocaleString() ?? 0} chars
                </p>
              </div>
            </div>
            <span className="shrink-0 text-xs text-slate-400">
              {latestSubmission.submittedAt}
            </span>
          </div>

          {latestSubmission.resumeText && (
            <div className="space-y-1.5">
              <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Extracted Resume Text Preview (PyMuPDF)
              </p>
              <pre className="max-h-56 overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950/70 p-4 font-sans text-xs leading-relaxed text-slate-300">
                {latestSubmission.resumeText}
              </pre>
            </div>
          )}

          <div className="space-y-1.5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Job Description Snippet
            </p>
            <p className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 text-xs leading-relaxed text-slate-400">
              {latestSubmission.jobDescriptionPreview}
            </p>
          </div>
        </Card>
      )}

      {/* Top Row: Compatibility Score + Recharts Breakdown Shell */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Compatibility Score Card */}
        <Card className="flex flex-col items-center justify-center text-center">
          <Badge variant="amber" className="mb-4">
            Awaiting Gemini Scoring
          </Badge>
          <div className="flex h-36 w-36 flex-col items-center justify-center rounded-full border-8 border-slate-800 bg-slate-900/70 shadow-inner">
            <span className="text-4xl font-extrabold tracking-tight text-slate-300">
              —%
            </span>
            <span className="mt-1 text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Match Score
            </span>
          </div>
          <h2 className="mt-5 text-base font-semibold text-white">
            Overall Compatibility Score
          </h2>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
            Calculated on the backend from extracted PDF text and job requirements.
          </p>
        </Card>

        {/* Recharts Breakdown Container */}
        <Card className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-blue-400" />
              <h2 className="text-base font-semibold text-white">
                Category Breakdown Chart
              </h2>
            </div>
            <Badge variant="neutral">Recharts Ready (0% Baseline)</Badge>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={placeholderChartData}
                margin={{ top: 10, right: 16, left: -16, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="category"
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                  axisLine={{ stroke: '#334155' }}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                  axisLine={{ stroke: '#334155' }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '0.75rem',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="score" fill="#6366f1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-center text-xs text-slate-500">
            Bars remain at 0 until real category scores are returned by the backend API.
          </p>
        </Card>
      </div>

      {/* Matching Skills & Missing Skills */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-400" />
              <h2 className="text-base font-semibold text-white">
                Matching Skills
              </h2>
            </div>
            <Badge variant="neutral">0 detected</Badge>
          </div>
          <EmptyState
            icon={CheckCircle2}
            title="Matching skills will appear here"
            description="Skills present in both your uploaded resume and the job description will be listed as verified tags after Gemini analysis."
          />
        </Card>

        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <XCircle className="h-5 w-5 text-rose-400" />
              <h2 className="text-base font-semibold text-white">
                Missing Skills
              </h2>
            </div>
            <Badge variant="neutral">0 detected</Badge>
          </div>
          <EmptyState
            icon={XCircle}
            title="Skill gaps will appear here"
            description="Required or preferred skills from the job posting that were not found in your resume will be highlighted here."
          />
        </Card>
      </div>

      {/* Keyword Analysis */}
      <Card>
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Hash className="h-5 w-5 text-blue-400" />
            <h2 className="text-base font-semibold text-white">
              Keyword Analysis
            </h2>
          </div>
          <Badge variant="neutral">ATS Alignment</Badge>
        </div>
        <EmptyState
          icon={Hash}
          title="Keyword comparison awaiting backend extraction"
          description="Once PyMuPDF extracts your resume text, this panel will compare high-priority role keywords and tools against your resume."
        />
      </Card>

      {/* AI Recommendations & Improvement Suggestions */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-violet-400" />
              <h2 className="text-base font-semibold text-white">
                AI Recommendations
              </h2>
            </div>
            <Badge variant="violet">Gemini Powered</Badge>
          </div>
          <EmptyState
            icon={Sparkles}
            title="Tailored strategy awaiting Gemini API"
            description="High-level guidance on positioning your experience, projects, and summary for this specific role will appear here."
          />
        </Card>

        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Wrench className="h-5 w-5 text-blue-400" />
              <h2 className="text-base font-semibold text-white">
                Improvement Suggestions
              </h2>
            </div>
            <Badge variant="blue">Actionable Edits</Badge>
          </div>
          <EmptyState
            icon={Wrench}
            title="Resume rewrite tips awaiting analysis"
            description="Specific bullet-point rewrites, quantification prompts, and formatting improvements will appear here once connected."
          />
        </Card>
      </div>
    </div>
  );
}
