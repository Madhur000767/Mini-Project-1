import React from 'react';

export default function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  borderColor = 'border-blue-500/30',
  accentColor = 'text-blue-500 dark:text-blue-400'
}) {
  return (
    <div className={`relative overflow-hidden rounded-xl bg-white dark:bg-[#111827] border border-slate-200 dark:${borderColor} p-5 shadow-sm dark:shadow-lg dark:shadow-black/20 hover:border-slate-300 dark:hover:border-opacity-60 transition-all duration-200`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">{title}</span>
        {Icon && (
          <div className={`p-2 rounded-lg bg-slate-100 dark:bg-slate-800/60 ${accentColor}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>

      <div className="mt-3 flex items-baseline gap-2">
        <span className="text-2xl lg:text-3xl font-extrabold text-slate-900 dark:text-white tracking-tight">{value}</span>
        {trend && (
          <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${trend.positive ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'bg-red-500/15 text-red-600 dark:text-red-400'}`}>
            {trend.value}
          </span>
        )}
      </div>

      {subtitle && (
        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 font-medium">{subtitle}</p>
      )}
    </div>
  );
}
