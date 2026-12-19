import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Hash,
  Sparkles,
  Wrench,
  FileText,
  BarChart3,
  Award,
  ListOrdered,
  Info,
  UploadCloud,
  Loader2,
  AlertCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';
import EmptyState from '../components/ui/EmptyState';
import { fetchAnalysisById } from '../services/api';

function BulletList({ items, emptyText }) {
  if (!items || items.length === 0) {
    return <p className="text-xs italic text-slate-500">{emptyText}</p>;
  }
  return (
    <ul className="space-y-2 text-xs leading-relaxed text-slate-300">
      {items.map((item, idx) => (
        <li key={`${item}-${idx}`} className="flex items-start gap-2">
          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-blue-400" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

function SkillChips({ items, variant = 'neutral', emptyText }) {
  if (!items || items.length === 0) {
    return <p className="text-xs italic text-slate-500">{emptyText}</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {items.map((item, idx) => (
        <Badge key={`${item}-${idx}`} variant={variant} className="px-3 py-1">
          {item}
        </Badge>
      ))}
    </div>
  );
}

function formatDateTime(isoDate) {
  if (!isoDate) return '';
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return String(isoDate);
  return parsed.toLocaleString();
}

/**
 * 3. Analysis Results Page
 * Displays a newly created analysis OR fetches a saved report by URL ID
 * from GET /api/history/{analysis_id}.
 */
export default function ResultsPage({ latestAnalysis }) {
  const { analysisId } = useParams();

  const [fetchedReport, setFetchedReport] = useState({
    id: null,
    data: null,
    error: '',
  });

  const hasInstantMatch = Boolean(
    analysisId && latestAnalysis && latestAnalysis.id === analysisId
  );
  const needsFetch = Boolean(analysisId && !hasInstantMatch);

  useEffect(() => {
    if (!needsFetch || !analysisId) return;

    let cancelled = false;
    async function loadSavedReport() {
      try {
        const data = await fetchAnalysisById(analysisId);
        if (!cancelled) {
          setFetchedReport({ id: analysisId, data, error: '' });
        }
      } catch (err) {
        if (!cancelled) {
          setFetchedReport({
            id: analysisId,
            data: null,
            error:
              err instanceof Error
                ? err.message
                : 'Could not load the requested analysis report.',
          });
        }
      }
    }

    loadSavedReport();
    return () => {
      cancelled = true;
    };
  }, [analysisId, needsFetch]);

  const loading = Boolean(needsFetch && fetchedReport.id !== analysisId);
  const loadError =
    needsFetch && fetchedReport.id === analysisId ? fetchedReport.error : '';
  const activeAnalysis = !analysisId
    ? latestAnalysis
    : hasInstantMatch
    ? latestAnalysis
    : fetchedReport.id === analysisId
    ? fetchedReport.data
    : null;

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6">
        <Card className="flex flex-col items-center justify-center gap-3 p-12 text-center">
          <Loader2 className="h-7 w-7 animate-spin text-blue-400" />
          <p className="text-sm font-medium text-slate-200">
            Loading saved analysis report...
          </p>
        </Card>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 animate-fade-up">
        <Card className="p-8">
          <EmptyState
            icon={AlertCircle}
            badge="Report Unavailable"
            title="Could not load analysis report"
            description={loadError}
            action={
              <div className="flex flex-wrap items-center justify-center gap-3">
                <Link to="/history">
                  <Button variant="secondary">Back to History</Button>
                </Link>
                <Link to="/dashboard">
                  <Button>New Analysis</Button>
                </Link>
              </div>
            }
          />
        </Card>
      </div>
    );
  }

  if (!activeAnalysis) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 animate-fade-up">
        <Card className="p-8">
          <EmptyState
            icon={UploadCloud}
            badge="No Analysis Selected"
            title="No resume analysis selected"
            description="Run a new analysis on the Dashboard or open any saved report from your Analysis History."
            action={
              <div className="flex flex-wrap items-center justify-center gap-3">
                <Link to="/dashboard">
                  <Button size="lg">
                    <Sparkles className="h-4 w-4" />
                    Go to Analyzer Dashboard
                  </Button>
                </Link>
                <Link to="/history">
                  <Button variant="secondary" size="lg">
                    Browse Saved History
                  </Button>
                </Link>
              </div>
            }
          />
        </Card>
      </div>
    );
  }

  const {
    resume_filename: fileName,
    fileSize,
    resume_char_count: resumeCharCount,
    job_role: jobRole,
    job_description_char_count: jdCharCount,
    model_used: modelUsed,
    compatibility,
    matching_skills: matchingSkills,
    missing_skills: missingSkills,
    keyword_analysis: keywordAnalysis,
    resume_strengths: strengths,
    improvement_recommendations: recommendations,
    overall_summary: overallSummary,
    top_three_priorities: topThreePriorities,
    created_at: createdAt,
  } = activeAnalysis;

  const scoreGaugeData = [
    { name: 'Score', value: compatibility.score },
    { name: 'Remaining', value: Math.max(0, 100 - compatibility.score) },
  ];

  const breakdownChartData = [
    {
      metric: 'Required Skills',
      percentage: compatibility.required_coverage_percentage,
    },
    {
      metric: 'Preferred Skills',
      percentage: compatibility.preferred_coverage_percentage,
    },
    {
      metric: 'Keywords',
      percentage: keywordAnalysis.coverage_percentage,
    },
  ];

  const scoreColor =
    compatibility.score >= 75
      ? '#10b981'
      : compatibility.score >= 50
      ? '#6366f1'
      : '#f59e0b';

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 animate-fade-up">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="mb-2 flex items-center gap-4">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-slate-200"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Dashboard
            </Link>
            <Link
              to="/history"
              className="text-xs font-medium text-blue-400 hover:text-blue-300"
            >
              View History
            </Link>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Analysis Results
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Evaluation powered by PyMuPDF, Python scoring, and {modelUsed}.
          </p>
        </div>

        <Link to="/dashboard">
          <Button variant="secondary">Analyze Another Resume</Button>
        </Link>
      </div>

      {/* Submission Metadata Banner */}
      <Card className="border-blue-500/25 bg-blue-500/5" padding="p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-500/15 text-blue-400">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-sm font-semibold text-white">{jobRole}</h2>
                <Badge variant="emerald">Saved Report</Badge>
              </div>
              <p className="mt-1 text-xs text-slate-300">
                <span className="text-slate-400">Resume:</span> {fileName}
                {fileSize ? ` (${(fileSize / 1024).toFixed(1)} KB)` : ''} &bull;{' '}
                <span className="text-slate-400">Extracted:</span>{' '}
                {resumeCharCount.toLocaleString()} chars &bull;{' '}
                <span className="text-slate-400">Job Description:</span>{' '}
                {jdCharCount.toLocaleString()} chars
              </p>
            </div>
          </div>
          <span className="text-xs text-slate-400 shrink-0">
            {formatDateTime(createdAt)}
          </span>
        </div>
      </Card>

      {/* Top Row: Compatibility Score Gauge + Coverage Breakdown Chart */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center text-center">
          <Badge variant="violet" className="mb-3">
            {compatibility.label}
          </Badge>

          <div className="relative h-44 w-44">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={scoreGaugeData}
                  dataKey="value"
                  startAngle={90}
                  endAngle={-270}
                  innerRadius={56}
                  outerRadius={74}
                  stroke="none"
                >
                  <Cell fill={scoreColor} />
                  <Cell fill="#1e293b" />
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-3xl font-extrabold text-white">
                {compatibility.score}%
              </span>
              <span className="text-[11px] uppercase tracking-wider text-slate-400">
                Estimated Fit
              </span>
            </div>
          </div>

          <div className="mt-2 space-y-1 text-xs text-slate-400">
            <p>
              Required: {compatibility.required_matched_count}/
              {compatibility.required_total_count} ({compatibility.required_weight_applied}% weight)
            </p>
            <p>
              Preferred: {compatibility.preferred_matched_count}/
              {compatibility.preferred_total_count} ({compatibility.preferred_weight_applied}% weight)
            </p>
          </div>

          <p className="mt-4 flex items-start gap-1.5 rounded-xl border border-slate-800 bg-slate-900/60 p-3 text-left text-[11px] leading-relaxed text-slate-400">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-blue-400" />
            <span>{compatibility.disclaimer}</span>
          </p>
        </Card>

        <Card className="lg:col-span-2 flex flex-col justify-between">
          <div className="mb-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-blue-400" />
              <h2 className="text-base font-semibold text-white">
                Coverage Breakdown (%)
              </h2>
            </div>
            <Badge variant="blue">Deterministic Scoring</Badge>
          </div>

          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={breakdownChartData}
                margin={{ top: 10, right: 16, left: -12, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="metric"
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                  axisLine={{ stroke: '#334155' }}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                  axisLine={{ stroke: '#334155' }}
                />
                <Tooltip
                  formatter={(value) => [`${value}%`, 'Coverage']}
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '0.75rem',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="percentage" fill="#6366f1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <p className="mt-2 text-xs text-slate-500">
            Score weights: 70% required skills + 30% preferred skills (redistributed if one category is absent).
          </p>
        </Card>
      </div>

      {/* Overall Summary & Top 3 Improvement Priorities */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-violet-400" />
            <h2 className="text-base font-semibold text-white">
              Overall Analysis Summary
            </h2>
          </div>
          <p className="text-sm leading-relaxed text-slate-300">
            {overallSummary || 'No summary returned by the model.'}
          </p>
        </Card>

        <Card>
          <div className="mb-3 flex items-center gap-2">
            <ListOrdered className="h-5 w-5 text-blue-400" />
            <h2 className="text-base font-semibold text-white">
              Top 3 Priorities
            </h2>
          </div>
          {topThreePriorities && topThreePriorities.length > 0 ? (
            <ol className="space-y-2.5 text-xs leading-relaxed text-slate-300">
              {topThreePriorities.map((priority, idx) => (
                <li key={`${priority}-${idx}`} className="flex items-start gap-2.5">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-blue-500/15 text-[11px] font-bold text-blue-300">
                    {idx + 1}
                  </span>
                  <span>{priority}</span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-xs italic text-slate-500">
              No priorities specified.
            </p>
          )}
        </Card>
      </div>

      {/* Matching Skills & Missing Required / Preferred Skills */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-400" />
              <h2 className="text-base font-semibold text-white">
                Matching Skills
              </h2>
            </div>
            <Badge variant="emerald">{matchingSkills.length} matched</Badge>
          </div>

          {matchingSkills.length > 0 ? (
            <div className="space-y-3">
              {matchingSkills.map((item, idx) => (
                <div
                  key={`${item.skill}-${idx}`}
                  className="rounded-xl border border-slate-800 bg-slate-900/50 p-3.5"
                >
                  <p className="text-sm font-semibold text-emerald-300">
                    {item.skill}
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">
                    {item.reason}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs italic text-slate-500">
              No direct matching skills were detected between the resume and job description.
            </p>
          )}
        </Card>

        <div className="space-y-6">
          <Card>
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <XCircle className="h-5 w-5 text-rose-400" />
                <h2 className="text-base font-semibold text-white">
                  Missing Required Skills
                </h2>
              </div>
              <Badge variant="amber">{missingSkills.required.length} missing</Badge>
            </div>
            <SkillChips
              items={missingSkills.required}
              variant="amber"
              emptyText="No missing required skills identified."
            />
          </Card>

          <Card>
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <XCircle className="h-5 w-5 text-violet-400" />
                <h2 className="text-base font-semibold text-white">
                  Missing Preferred Skills
                </h2>
              </div>
              <Badge variant="violet">{missingSkills.preferred.length} missing</Badge>
            </div>
            <SkillChips
              items={missingSkills.preferred}
              variant="violet"
              emptyText="No missing preferred skills identified."
            />
          </Card>
        </div>
      </div>

      {/* Keyword Coverage */}
      <Card>
        <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Hash className="h-5 w-5 text-blue-400" />
            <h2 className="text-base font-semibold text-white">
              Keyword Analysis
            </h2>
          </div>
          <Badge variant="blue">
            {keywordAnalysis.coverage_percentage}% Keyword Coverage
          </Badge>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="space-y-2.5">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
              Matched Keywords ({keywordAnalysis.matched_keywords.length})
            </p>
            <SkillChips
              items={keywordAnalysis.matched_keywords}
              variant="emerald"
              emptyText="No matching keywords found."
            />
          </div>

          <div className="space-y-2.5">
            <p className="text-xs font-semibold uppercase tracking-wider text-amber-300">
              Missing Keywords ({keywordAnalysis.missing_keywords.length})
            </p>
            <SkillChips
              items={keywordAnalysis.missing_keywords}
              variant="amber"
              emptyText="All important keywords are present."
            />
          </div>
        </div>
      </Card>

      {/* Resume Strengths */}
      <Card>
        <div className="mb-5 flex items-center gap-2">
          <Award className="h-5 w-5 text-emerald-400" />
          <h2 className="text-base font-semibold text-white">
            Resume Strengths
          </h2>
        </div>

        <div className="grid gap-6 sm:grid-cols-2">
          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Relevant Projects
            </h3>
            <BulletList
              items={strengths.relevant_projects}
              emptyText="No specific matching projects noted in the resume."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Technical Skills
            </h3>
            <SkillChips
              items={strengths.technical_skills}
              variant="blue"
              emptyText="No matching technical skills highlighted."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Internships &amp; Certifications
            </h3>
            <BulletList
              items={strengths.internships_and_certifications}
              emptyText="No relevant internships or certifications listed."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Relevant Achievements
            </h3>
            <BulletList
              items={strengths.relevant_achievements}
              emptyText="No quantified achievements highlighted."
            />
          </div>
        </div>
      </Card>

      {/* AI Improvement Recommendations */}
      <Card>
        <div className="mb-5 flex items-center gap-2">
          <Wrench className="h-5 w-5 text-blue-400" />
          <h2 className="text-base font-semibold text-white">
            AI Improvement Recommendations
          </h2>
        </div>

        <div className="grid gap-6 sm:grid-cols-2">
          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              General Resume Improvements
            </h3>
            <BulletList
              items={recommendations.general_suggestions}
              emptyText="No general suggestions provided."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Project Description Improvements
            </h3>
            <BulletList
              items={recommendations.project_description_suggestions}
              emptyText="No project description suggestions provided."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Highlighting Technical Skills
            </h3>
            <BulletList
              items={recommendations.technical_skill_highlights}
              emptyText="No technical skill highlight suggestions provided."
            />
          </div>

          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Addressing Missing Experience or Evidence
            </h3>
            <BulletList
              items={recommendations.missing_experience_suggestions}
              emptyText="No missing experience suggestions provided."
            />
          </div>
        </div>
      </Card>
    </div>
  );
}
