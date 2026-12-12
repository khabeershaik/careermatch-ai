import React from 'react';
import Card from './Card';
import Badge from './Badge';

/**
 * Dashboard statistics card. Supports displaying a placeholder status badge
 * when backend data is not yet connected.
 */
export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  statusLabel,
  accent = 'blue',
}) {
  const iconColors = {
    blue: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
    violet: 'bg-violet-500/10 text-violet-400 border-violet-500/20',
    slate: 'bg-slate-800 text-slate-300 border-slate-700',
  };

  return (
    <Card hover padding="p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <p className="text-2xl font-bold tracking-tight text-white">
            {value}
          </p>
        </div>

        {Icon && (
          <div
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border ${iconColors[accent]}`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>

      <div className="mt-4 flex items-center justify-between gap-2">
        <span className="text-xs text-slate-400">{subtitle}</span>
        {statusLabel && <Badge variant="amber">{statusLabel}</Badge>}
      </div>
    </Card>
  );
}
