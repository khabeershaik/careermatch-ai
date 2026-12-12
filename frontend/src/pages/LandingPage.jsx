import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Sparkles,
  FileSearch,
  Target,
  Lightbulb,
  History,
  ShieldCheck,
  CheckCircle2,
} from 'lucide-react';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';

const features = [
  {
    icon: Target,
    title: 'Compatibility Scoring',
    description:
      'Measure how closely your resume aligns with a target role across technical skills, experience, and core requirements.',
    accent: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
  },
  {
    icon: FileSearch,
    title: 'Matching & Missing Skills',
    description:
      'Quickly see which qualifications you already demonstrate and which critical skills or keywords are missing.',
    accent: 'text-violet-400 bg-violet-500/10 border-violet-500/20',
  },
  {
    icon: Lightbulb,
    title: 'AI-Powered Recommendations',
    description:
      'Receive structured, actionable suggestions to tailor bullet points and improve ATS readability using Gemini.',
    accent: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
  },
  {
    icon: History,
    title: 'Saved Analysis History',
    description:
      'Track every resume comparison by date, job role, and compatibility score so you can iterate with confidence.',
    accent: 'text-violet-400 bg-violet-500/10 border-violet-500/20',
  },
];

const steps = [
  {
    step: '01',
    title: 'Upload Your Resume',
    description: 'Drop your PDF resume into the analyzer with client-side file validation.',
  },
  {
    step: '02',
    title: 'Paste Job Description',
    description: 'Add the target job role and full description you are applying for.',
  },
  {
    step: '03',
    title: 'Review AI Insights',
    description: 'Inspect compatibility scores, skill gaps, keyword coverage, and tailored edits.',
  },
];

/**
 * 1. Landing Page
 * Introduces CareerMatch AI, explains the workflow, highlights features, and
 * directs users to the Dashboard.
 */
export default function LandingPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
      {/* Hero Section */}
      <section className="mx-auto max-w-3xl text-center animate-fade-up">
        <Badge variant="violet" className="mb-5">
          <Sparkles className="h-3.5 w-3.5" />
          AI-Powered Resume &amp; Job Description Analyzer
        </Badge>

        <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
          Tailor your resume to every role with{' '}
          <span className="bg-gradient-to-r from-blue-400 via-indigo-400 to-violet-400 bg-clip-text text-transparent">
            precision insights
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-400 sm:text-lg">
          CareerMatch AI compares your PDF resume against any job description to
          uncover skill matches, missing keywords, and actionable improvements
          before you hit apply.
        </p>

        <div className="mt-9 flex flex-col items-center justify-center gap-3.5 sm:flex-row">
          <Link to="/dashboard">
            <Button size="lg">
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
          <Link to="/results">
            <Button variant="secondary" size="lg">
              Preview Results Layout
            </Button>
          </Link>
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-blue-400" />
            PDF Resume Support
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-3.5 w-3.5 text-violet-400" />
            Skill &amp; Keyword Gap Detection
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
            Backend-Secured Gemini API
          </span>
        </div>
      </section>

      {/* How It Works */}
      <section className="mt-20">
        <div className="mb-8 text-center">
          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            How CareerMatch AI Works
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            A simple three-step workflow built to help you apply smarter.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {steps.map((item) => (
            <Card key={item.step} hover className="relative overflow-hidden">
              <span className="text-xs font-bold tracking-widest text-blue-400">
                STEP {item.step}
              </span>
              <h3 className="mt-2 text-lg font-semibold text-white">
                {item.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">
                {item.description}
              </p>
            </Card>
          ))}
        </div>
      </section>

      {/* Feature Highlights */}
      <section className="mt-20">
        <div className="mb-8 text-center">
          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Everything you need to evaluate job fit
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Built with React, FastAPI, PyMuPDF, and Google Gemini.
          </p>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          {features.map(({ icon: Icon, title, description, accent }) => (
            <Card key={title} hover>
              <div className="flex items-start gap-4">
                <div
                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${accent}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-white">{title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-400">
                    {description}
                  </p>
                </div>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="mt-20">
        <Card className="border-blue-500/20 bg-gradient-to-br from-[#0f172a] via-[#0d1322] to-[#15132b] text-center p-8 sm:p-12">
          <h2 className="text-2xl font-bold text-white sm:text-3xl">
            Ready to test your resume?
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-slate-400">
            Head to the Dashboard to upload your PDF resume, paste a job
            description, and validate your inputs.
          </p>
          <div className="mt-6">
            <Link to="/dashboard">
              <Button size="lg">
                Open Analyzer Dashboard
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </Card>
      </section>
    </div>
  );
}
