import React from 'react';

/**
 * Reusable Card container with deep navy/charcoal styling and subtle border.
 */
export default function Card({
  children,
  className = '',
  hover = false,
  padding = 'p-6',
}) {
  return (
    <div
      className={`rounded-2xl border border-slate-800/90 bg-[#0d1322]/90 backdrop-blur-sm shadow-xl shadow-black/20 ${padding} ${
        hover
          ? 'transition-all duration-200 hover:border-slate-700 hover:bg-[#10182b]'
          : ''
      } ${className}`}
    >
      {children}
    </div>
  );
}
