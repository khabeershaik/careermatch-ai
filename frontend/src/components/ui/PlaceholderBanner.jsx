import React from 'react';
import { Info } from 'lucide-react';
import Badge from './Badge';

/**
 * Clearly communicates when a section or page is using Phase 1 placeholder states
 * awaiting backend API and Google Gemini integration.
 */
export default function PlaceholderBanner({ title, description, badge = 'Phase 1 UI Preview' }) {
  return (
    <div className="rounded-2xl border border-amber-500/25 bg-amber-500/5 px-5 py-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-amber-500/15 text-amber-300">
            <Info className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-amber-200">{title}</p>
            <p className="mt-0.5 text-xs leading-relaxed text-slate-300">
              {description}
            </p>
          </div>
        </div>
        <Badge variant="amber" className="self-start sm:self-center shrink-0">
          {badge}
        </Badge>
      </div>
    </div>
  );
}
