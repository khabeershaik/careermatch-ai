import React from 'react';
import { Sparkles } from 'lucide-react';

/**
 * Minimal SaaS footer displayed across all pages.
 */
export default function Footer() {
  return (
    <footer className="border-t border-slate-800/70 bg-[#060911] py-8">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-6">
        <div className="flex items-center gap-2 text-slate-400">
          <Sparkles className="h-3.5 w-3.5 text-blue-400" />
          <span className="font-medium text-slate-300">CareerMatch AI</span>
          <span>• Resume &amp; Job Description Analyzer</span>
        </div>
        <p>Phase 1 UI Foundation — FastAPI &amp; Gemini integration coming next.</p>
      </div>
    </footer>
  );
}
