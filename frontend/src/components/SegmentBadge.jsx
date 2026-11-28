import React from 'react';

const BADGE_CONFIG = {
  'Champions': {
    bg: 'bg-emerald-500/15',
    text: 'text-emerald-700 dark:text-emerald-400',
    border: 'border-emerald-500/30',
    label: '👑 Champions'
  },
  'Potential VIP': {
    bg: 'bg-blue-500/15',
    text: 'text-blue-700 dark:text-blue-400',
    border: 'border-blue-500/30',
    label: '⭐ Potential VIP'
  },
  'High Value At Risk': {
    bg: 'bg-red-500/15',
    text: 'text-red-700 dark:text-red-400',
    border: 'border-red-500/40 animate-pulse',
    label: '🚨 Valuable Customers at Risk'
  },
  'Needs Attention': {
    bg: 'bg-amber-500/15',
    text: 'text-amber-700 dark:text-amber-400',
    border: 'border-amber-500/30',
    label: '⚠️ Needs Attention'
  },
  'Low Value Risk': {
    bg: 'bg-slate-500/15',
    text: 'text-slate-700 dark:text-slate-300',
    border: 'border-slate-500/30',
    label: '📉 Low Value Risk'
  },
  'Standard / Casual': {
    bg: 'bg-slate-500/15',
    text: 'text-slate-600 dark:text-slate-400',
    border: 'border-slate-400/30',
    label: '☕ Standard / Casual'
  }
};

export default function SegmentBadge({ segment, className = '' }) {
  const conf = BADGE_CONFIG[segment] || {
    bg: 'bg-slate-500/15',
    text: 'text-slate-700 dark:text-slate-300',
    border: 'border-slate-400/30',
    label: segment || 'Unknown'
  };

  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold tracking-wide border ${conf.bg} ${conf.text} ${conf.border} ${className}`}>
      {conf.label}
    </span>
  );
}
