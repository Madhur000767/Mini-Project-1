import React, { useEffect, useState } from 'react';
import {
  Users,
  DollarSign,
  AlertTriangle,
  TrendingUp,
  PieChart as PieIcon,
  BarChart3,
  Lightbulb,
  ArrowUpRight,
  Sparkles
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip as RechartsTooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from 'recharts';
import MetricCard from '../components/MetricCard';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';

export default function Dashboard() {
  const { isDark } = useTheme();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [aiBriefing, setAiBriefing] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);

  const handleGenerateAiBriefing = async () => {
    if (!data?.summary) return;
    try {
      setAiLoading(true);
      const res = await api.analyzePortfolioWithAi(data.summary);
      setAiBriefing(res.insights || null);
    } catch (err) {
      console.error('Failed to generate AI executive insights:', err);
    } finally {
      setAiLoading(false);
    }
  };

  useEffect(() => {
    async function load() {
      try {
        setLoading(true);
        const res = await api.getDashboard();
        setData(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const tooltipStyle = isDark
    ? { backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '8px', color: '#F8FAFC' }
    : { backgroundColor: '#FFFFFF', borderColor: '#E2E8F0', borderRadius: '8px', color: '#0F172A', boxShadow: '0 4px 12px rgba(0,0,0,0.08)' };

  const gridColor = isDark ? '#1E293B' : '#F1F5F9';
  const axisColor = isDark ? '#64748B' : '#94A3B8';

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-sky-500/20 border-t-sky-500 rounded-full animate-spin"></div>
          <p className="text-sm text-slate-500 dark:text-slate-400 font-medium">Loading customer insights...</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-8">
        <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400">
          <h3 className="font-bold text-base mb-1">Could not load customer data</h3>
          <p className="text-sm">{error || 'Please check that the backend is running.'}</p>
        </div>
      </div>
    );
  }

  const { summary, segments, clv_distribution, churn_distribution, insights } = data;

  return (
    <div className="p-6 sm:p-8 space-y-8 max-w-7xl mx-auto">
      {/* Empty State Banner if no customers uploaded */}
      {summary.total_customers === 0 && (
        <div className="p-5 rounded-xl bg-sky-50 dark:bg-sky-500/10 border border-sky-200 dark:border-sky-500/30 text-sky-800 dark:text-sky-300 flex items-start gap-3">
          <Lightbulb className="w-5 h-5 shrink-0 mt-0.5 text-sky-600 dark:text-sky-400" />
          <div>
            <h3 className="font-semibold text-sm">Awaiting Customer Data</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5 leading-relaxed">
              No customer records have been uploaded yet. Go to <strong className="text-slate-900 dark:text-white">Analyze Multiple Customers</strong> to upload your customer CSV or download the sample dataset to test predictions.
            </p>
          </div>
        </div>
      )}

      {/* 1. Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <MetricCard
          title="Total Customers"
          value={summary.total_customers.toLocaleString()}
          subtitle="Total customer profiles"
          icon={Users}
          borderColor="border-sky-500/30"
          accentColor="text-sky-500 dark:text-sky-400"
        />
        <MetricCard
          title="Expected Revenue (Next 6 Months)"
          value={`$${Math.round(summary.total_predicted_clv).toLocaleString()}`}
          subtitle="Estimated revenue from customers"
          icon={DollarSign}
          borderColor="border-emerald-500/30"
          accentColor="text-emerald-500 dark:text-emerald-400"
        />
        <MetricCard
          title="Customers Likely to Leave"
          value={`${summary.avg_churn_risk}%`}
          subtitle="Average risk of customers stopping purchases"
          icon={TrendingUp}
          borderColor="border-amber-500/30"
          accentColor="text-amber-500 dark:text-amber-400"
        />
        <MetricCard
          title="Valuable Customers at Risk"
          value={summary.high_risk_count.toLocaleString()}
          subtitle={`$${Math.round(summary.high_risk_revenue).toLocaleString()} revenue at risk`}
          icon={AlertTriangle}
          borderColor="border-red-500/30"
          accentColor="text-red-500 dark:text-red-400"
        />
      </div>

      {/* 2. Charts Row: Customer Groups & Leaving Risk */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Customer Groups Donut */}
        <div className="lg:col-span-5 bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl transition-colors duration-200">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Customer Groups</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Customers grouped by value and risk</p>
            </div>
            <PieIcon className="w-5 h-5 text-slate-400" />
          </div>

          {segments.length === 0 ? (
            <div className="h-64 w-full flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 text-xs gap-2">
              <PieIcon className="w-8 h-8 opacity-40" />
              <span>No customer groups yet</span>
            </div>
          ) : (
            <>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={segments}
                      dataKey="count"
                      nameKey="segment"
                      cx="50%"
                      cy="50%"
                      innerRadius={65}
                      outerRadius={95}
                      paddingAngle={3}
                    >
                      {segments.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={entry.color}
                          stroke={isDark ? '#0B0F19' : '#FFFFFF'}
                          strokeWidth={2}
                        />
                      ))}
                    </Pie>
                    <RechartsTooltip
                      contentStyle={tooltipStyle}
                      formatter={(value, name) => [`${value.toLocaleString()} customers`, name]}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-2 gap-2 mt-4 pt-4 border-t border-slate-200 dark:border-slate-800">
                {segments.map((seg) => (
                  <div key={seg.segment} className="flex items-center gap-2 text-xs">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: seg.color }}></span>
                    <span className="text-slate-700 dark:text-slate-300 truncate">{seg.segment}:</span>
                    <span className="font-bold text-slate-900 dark:text-white ml-auto">{seg.percentage}%</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Customer Leaving Risk Histogram */}
        <div className="lg:col-span-7 bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl flex flex-col justify-between transition-colors duration-200">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Customer Leaving Risk</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">Number of customers in each risk range</p>
              </div>
              <BarChart3 className="w-5 h-5 text-slate-400" />
            </div>

            {churn_distribution.length === 0 ? (
              <div className="h-64 w-full flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 text-xs gap-2">
                <BarChart3 className="w-8 h-8 opacity-40" />
                <span>No risk distribution data yet</span>
              </div>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={churn_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                    <XAxis dataKey="range" stroke={axisColor} fontSize={11} />
                    <YAxis stroke={axisColor} fontSize={11} />
                    <RechartsTooltip
                      contentStyle={tooltipStyle}
                      formatter={(val) => [`${val.toLocaleString()} customers`, 'Customers']}
                    />
                    <Bar dataKey="count" fill="#38BDF8" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
            <span>High Risk Cutoff: <strong className="text-slate-800 dark:text-slate-200">&ge; 50%</strong></span>
            <span>Customers at or above 50% risk: <strong className="text-amber-600 dark:text-amber-400">{summary.high_risk_count.toLocaleString()} customers</strong></span>
          </div>
        </div>
      </div>

      {/* 3. Estimated Revenue per Customer Distribution */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl transition-colors duration-200">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Estimated Revenue per Customer</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">Number of customers by estimated 6-month spend</p>
          </div>
          <DollarSign className="w-5 h-5 text-emerald-500 dark:text-emerald-400" />
        </div>

        {clv_distribution.length === 0 ? (
          <div className="h-64 w-full flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 text-xs gap-2">
            <DollarSign className="w-8 h-8 opacity-40" />
            <span>No revenue distribution data yet</span>
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={clv_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="range" stroke={axisColor} fontSize={11} />
                <YAxis stroke={axisColor} fontSize={11} />
                <RechartsTooltip
                  contentStyle={tooltipStyle}
                  formatter={(val) => [`${val.toLocaleString()} customers`, 'Customers']}
                />
                <Bar dataKey="count" fill="#10B981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 4. Important Business Insights & Groq AI Synthesis */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-amber-500 dark:text-amber-400" />
            <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Important Business Insights</h2>
          </div>
          {summary.total_customers > 0 && (
            <button
              onClick={handleGenerateAiBriefing}
              disabled={aiLoading}
              className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-sky-500/10 via-indigo-500/10 to-purple-500/10 hover:from-sky-500/20 hover:to-indigo-500/20 border border-sky-500/30 text-sky-700 dark:text-sky-300 text-xs font-bold transition-all disabled:opacity-50"
            >
              <Sparkles className="w-4 h-4 text-sky-500 animate-pulse" />
              {aiLoading ? 'Synthesizing with Groq AI...' : 'Generate Groq AI Executive Brief'}
            </button>
          )}
        </div>

        {/* AI Briefing Card if generated */}
        {aiBriefing && (
          <div className="p-5 rounded-xl bg-gradient-to-br from-indigo-500/10 via-purple-500/10 to-sky-500/10 border border-indigo-500/30 space-y-3 transition-all">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400">
                <Sparkles className="w-4 h-4" />
                <h3 className="text-xs font-bold uppercase tracking-wider">
                  Groq Executive Briefing: {aiBriefing.headline}
                </h3>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-700 dark:text-indigo-300 font-bold uppercase border border-indigo-500/30">
                AI Portfolio Analysis
              </span>
            </div>

            <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed font-medium">
              {aiBriefing.executive_brief}
            </p>

            {aiBriefing.strategic_priorities?.length > 0 && (
              <div className="pt-1">
                <span className="text-[10px] uppercase font-bold text-slate-500 dark:text-slate-400 block mb-1">
                  Strategic Retention Priorities (Matched to Data)
                </span>
                <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                  {aiBriefing.strategic_priorities.map((item, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-sky-500 font-bold">•</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {insights.length === 0 ? (
          <div className="p-8 rounded-xl border border-dashed border-slate-300 dark:border-slate-800 bg-white dark:bg-[#111827] text-center text-slate-500 dark:text-slate-400 text-xs">
            <p className="font-medium text-slate-700 dark:text-slate-300 mb-1">No retention recommendations yet</p>
            <p>Scored customer records will generate prioritized business retention strategies here.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {insights.map((ins) => (
              <div
                key={ins.id}
                className={`p-5 rounded-xl border bg-white dark:bg-[#111827] flex flex-col justify-between transition-all duration-200 shadow-sm dark:shadow-none ${
                  ins.type === 'risk'
                    ? 'border-red-200 dark:border-red-500/30 hover:border-red-400 dark:hover:border-red-500/60'
                    : ins.type === 'growth'
                    ? 'border-sky-200 dark:border-sky-500/30 hover:border-sky-400 dark:hover:border-sky-500/60'
                    : 'border-emerald-200 dark:border-emerald-500/30 hover:border-emerald-400 dark:hover:border-emerald-500/60'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className={`text-[11px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${
                      ins.type === 'risk'
                        ? 'bg-red-50 dark:bg-red-500/15 text-red-600 dark:text-red-400'
                        : ins.type === 'growth'
                        ? 'bg-sky-50 dark:bg-sky-500/15 text-sky-600 dark:text-sky-400'
                        : 'bg-emerald-50 dark:bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                    }`}>
                      {ins.stat}
                    </span>
                    <ArrowUpRight className="w-4 h-4 text-slate-400 dark:text-slate-500" />
                  </div>
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-2">{ins.title}</h3>
                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{ins.description}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
