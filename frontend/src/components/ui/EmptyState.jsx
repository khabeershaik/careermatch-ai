import React from 'react';
import Badge from './Badge';

/**
 * Reusable dashed placeholder/empty state for sections awaiting backend data.
 */
export default function EmptyState({
  icon: Icon,
  title,
  description,
  badge = 'Awaiting Backend Integration',
  action,
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-700/80 bg-slate-900/40 px-6 py-10 text-center">
      {Icon && (
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-800 bg-slate-800/70 text-slate-400">
          <Icon className="h-5 w-5" />
        </div>
      )}
      {badge && (
        <Badge variant="neutral" className="mb-3">
          {badge}
        </Badge>
      )}
      <h3 className="text-sm font-semibold text-slate-200">{title}</h3>
      <p className="mt-1.5 max-w-md text-xs leading-relaxed text-slate-400">
        {description}
      </p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
