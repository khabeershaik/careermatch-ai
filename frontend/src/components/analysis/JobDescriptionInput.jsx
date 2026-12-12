import React from 'react';
import { AlertCircle, Briefcase } from 'lucide-react';

export const MIN_JD_LENGTH = 50;

/**
 * Reusable Job Role + Job Description input section with character count and validation.
 */
export default function JobDescriptionInput({
  jobRole,
  onJobRoleChange,
  jobDescription,
  onJobDescriptionChange,
  error,
  disabled = false,
}) {
  const charCount = jobDescription.trim().length;
  const wordCount = jobDescription.trim()
    ? jobDescription.trim().split(/\s+/).length
    : 0;

  return (
    <div className="space-y-4">
      {/* Target Job Role */}
      <div className="space-y-1.5">
        <label
          htmlFor="job-role"
          className="block text-sm font-medium text-slate-200"
        >
          Target Job Role <span className="text-xs font-normal text-slate-400">(optional)</span>
        </label>
        <div className="relative">
          <Briefcase className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            id="job-role"
            type="text"
            disabled={disabled}
            value={jobRole}
            onChange={(e) => onJobRoleChange(e.target.value)}
            placeholder="e.g. Full-Stack Developer, Frontend Engineer"
            className="w-full rounded-xl border border-slate-700/90 bg-slate-900/60 py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 disabled:cursor-not-allowed disabled:opacity-60"
          />
        </div>
      </div>

      {/* Job Description Textarea */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <label
            htmlFor="job-description"
            className="block text-sm font-medium text-slate-200"
          >
            Job Description <span className="text-rose-400">*</span>
          </label>
          <span className="text-xs text-slate-400">
            {wordCount} {wordCount === 1 ? 'word' : 'words'} • {charCount} chars
          </span>
        </div>

        <textarea
          id="job-description"
          rows={7}
          disabled={disabled}
          value={jobDescription}
          onChange={(e) => onJobDescriptionChange(e.target.value)}
          placeholder="Paste the full job description here (responsibilities, required skills, qualifications)..."
          className={`w-full resize-y rounded-xl border bg-slate-900/60 px-4 py-3 text-sm leading-relaxed text-slate-100 placeholder:text-slate-500 focus:outline-none focus:ring-2 disabled:cursor-not-allowed disabled:opacity-60 ${
            error
              ? 'border-rose-500/60 focus:border-rose-500 focus:ring-rose-500/20'
              : 'border-slate-700/90 focus:border-blue-500 focus:ring-blue-500/20'
          }`}
        />

        <div className="flex items-center justify-between gap-2">
          {error ? (
            <p className="flex items-center gap-1.5 text-xs text-rose-400" role="alert">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" />
              {error}
            </p>
          ) : (
            <p className="text-xs text-slate-500">
              Minimum {MIN_JD_LENGTH} characters required for accurate analysis.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
