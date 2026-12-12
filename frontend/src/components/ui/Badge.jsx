import React from 'react';

/**
 * Reusable status/category pill badge.
 */
export default function Badge({ children, variant = 'neutral', className = '' }) {
  const variants = {
    neutral: 'bg-slate-800/90 text-slate-300 border-slate-700/80',
    blue: 'bg-blue-500/10 text-blue-300 border-blue-500/25',
    violet: 'bg-violet-500/10 text-violet-300 border-violet-500/25',
    amber: 'bg-amber-500/10 text-amber-300 border-amber-500/25',
    emerald: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/25',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${variants[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
