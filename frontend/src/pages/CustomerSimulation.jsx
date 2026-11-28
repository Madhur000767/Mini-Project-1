import React, { useState } from 'react';
import {
  Sliders,
  Sparkles,
  ArrowRight,
  RefreshCw,
  Info,
  DollarSign,
  TrendingUp,
  CheckCircle2,
  AlertTriangle
} from 'lucide-react';
import MetricCard from '../components/MetricCard';
import SegmentBadge from '../components/SegmentBadge';
import { api } from '../services/api';

const DEFAULT_INPUTS = {
  customer_id: 'SIMULATED_CUSTOMER',
  recency_days: 45.0,
  frequency: 4,
  monetary_value: 850.0,
  tenure_days: 180.0,
  avg_order_value: 212.50,
  avg_units_per_order: 120.0,
  product_diversity: 25,
  discount_dependency: 0.40,
  avg_purchase_interval_days: 30.0,
  save_to_db: false
};

export default function CustomerSimulation() {
  const [inputs, setInputs] = useState(DEFAULT_INPUTS);
  const [baseline, setBaseline] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleInputChange = (field, value) => {
    setInputs(prev => {
      const updated = { ...prev, [field]: value };
      // auto update AOV if monetary or frequency changes
      if (field === 'monetary_value' || field === 'frequency') {
        const freq = field === 'frequency' ? value : prev.frequency;
        const mon = field === 'monetary_value' ? value : prev.monetary_value;
        updated.avg_order_value = Math.round((mon / Math.max(freq, 1)) * 100) / 100;
      }
      return updated;
    });
  };

  const handleRunSimulation = async (e) => {
    if (e) e.preventDefault();
    try {
      setLoading(true);
      setError(null);
      const res = await api.predictSingle(inputs);
      setResult(res);
      if (!baseline) {
        setBaseline(res);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setInputs(DEFAULT_INPUTS);
    setBaseline(null);
    setResult(null);
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Simulation Header Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-amber-500/10 border border-amber-500/30 transition-colors">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-amber-500/20 text-amber-600 dark:text-amber-400">
            <Sliders className="w-5 h-5" />
          </div>
          <div>
            <h2 className="font-bold text-slate-900 dark:text-white text-base">Try Different Scenarios</h2>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Change customer activity values to see how revenue forecast and leaving risk change.
            </p>
          </div>
        </div>
        <span className="text-xs font-semibold px-3 py-1 rounded-full bg-amber-500/20 text-amber-700 dark:text-amber-400 border border-amber-500/40 shrink-0">
          INTERACTIVE TEST MODE
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Input Controls Form */}
        <div className="lg:col-span-7 bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-6 transition-colors">
          <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
            <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Change Customer Values</h2>
            <button
              type="button"
              onClick={handleReset}
              className="text-xs text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white flex items-center gap-1.5 transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Reset to Defaults
            </button>
          </div>

          <form onSubmit={handleRunSimulation} className="space-y-5">
            {/* Row 1: Recency & Frequency */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Days Since Last Order: <span className="text-sky-500 dark:text-sky-400 font-bold">{inputs.recency_days} days</span>
                </label>
                <input
                  type="range"
                  min="1"
                  max="365"
                  step="1"
                  value={inputs.recency_days}
                  onChange={(e) => handleInputChange('recency_days', parseFloat(e.target.value))}
                  className="w-full accent-sky-500 h-2 bg-slate-200 dark:bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Total Orders Made: <span className="text-sky-500 dark:text-sky-400 font-bold">{inputs.frequency} orders</span>
                </label>
                <input
                  type="range"
                  min="1"
                  max="100"
                  step="1"
                  value={inputs.frequency}
                  onChange={(e) => handleInputChange('frequency', parseInt(e.target.value))}
                  className="w-full accent-sky-500 h-2 bg-slate-200 dark:bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>
            </div>

            {/* Row 2: Monetary & Tenure */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Total Money Spent ($): <span className="text-emerald-600 dark:text-emerald-400 font-bold">${inputs.monetary_value.toLocaleString()}</span>
                </label>
                <input
                  type="number"
                  min="10"
                  max="50000"
                  step="50"
                  value={inputs.monetary_value}
                  onChange={(e) => handleInputChange('monetary_value', parseFloat(e.target.value) || 0)}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Days as a Customer: <span className="text-slate-800 dark:text-slate-200 font-bold">{inputs.tenure_days} days</span>
                </label>
                <input
                  type="range"
                  min="1"
                  max="375"
                  step="1"
                  value={inputs.tenure_days}
                  onChange={(e) => handleInputChange('tenure_days', parseFloat(e.target.value))}
                  className="w-full accent-sky-500 h-2 bg-slate-200 dark:bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>
            </div>

            {/* Row 3: Diversity & Discount Dependency */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Different Items Purchased: <span className="text-slate-800 dark:text-slate-200 font-bold">{inputs.product_diversity} items</span>
                </label>
                <input
                  type="number"
                  min="1"
                  max="300"
                  value={inputs.product_diversity}
                  onChange={(e) => handleInputChange('product_diversity', parseInt(e.target.value) || 1)}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5">
                  Orders with Discounts (%): <span className="text-slate-800 dark:text-slate-200 font-bold">{Math.round(inputs.discount_dependency * 100)}%</span>
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={inputs.discount_dependency}
                  onChange={(e) => handleInputChange('discount_dependency', parseFloat(e.target.value))}
                  className="w-full accent-sky-500 h-2 bg-slate-200 dark:bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white font-bold rounded-lg text-sm shadow-md shadow-sky-500/20 transition-all flex items-center justify-center gap-2"
            >
              <Sparkles className="w-4 h-4" />
              {loading ? 'Calculating Scenario...' : 'Run Scenario'}
            </button>
          </form>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-5 space-y-6">
          {error && (
            <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-sm">
              {error}
            </div>
          )}

          {!result && !loading && (
            <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-8 text-center flex flex-col items-center justify-center min-h-[350px] shadow-sm dark:shadow-xl transition-colors">
              <Sliders className="w-10 h-10 text-slate-300 dark:text-slate-600 mb-3" />
              <h3 className="text-base font-bold text-slate-900 dark:text-white mb-1">Ready to Test Scenarios</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 max-w-xs">
                Adjust customer values on the left and click "Run Scenario" to see estimated results.
              </p>
            </div>
          )}

          {result && (
            <div className="space-y-5">
              <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-5 transition-colors">
                <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider">Scenario Result</h3>
                  <SegmentBadge segment={result.customer_segment} />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 transition-colors">
                    <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase">Expected Revenue (Next 6 Months)</span>
                    <p className="text-2xl font-extrabold text-emerald-600 dark:text-emerald-400 mt-1">${result.predicted_clv.toLocaleString()}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 transition-colors">
                    <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase">Estimated Risk of Leaving</span>
                    <p className="text-2xl font-extrabold text-amber-500 dark:text-amber-400 mt-1">{result.churn_probability}%</p>
                  </div>
                </div>

                <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 transition-colors">
                  <span className="text-xs font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider block mb-1">
                    🎯 Suggested Strategy: {result.recommended_action}
                  </span>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                    {result.action_tactics || result.action_explanation}
                  </p>
                </div>

                {result.ai_analysis && (
                  <div className="p-4 rounded-xl bg-gradient-to-br from-indigo-500/10 via-purple-500/10 to-sky-500/10 border border-indigo-500/30 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400">
                        <Sparkles className="w-4 h-4 animate-pulse" />
                        <h4 className="text-xs font-bold uppercase tracking-wider">Groq AI Retention Diagnosis</h4>
                      </div>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-700 dark:text-indigo-300 font-bold uppercase border border-indigo-500/30">
                        {result.ai_analysis.churn_risk_level || 'Validated'}
                      </span>
                    </div>

                    <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed font-medium">
                      {result.ai_analysis.executive_summary}
                    </p>

                    {result.ai_analysis.key_drivers?.length > 0 && (
                      <div>
                        <span className="text-[10px] uppercase font-bold text-slate-500 dark:text-slate-400 block mb-1">
                          Key Drivers (Matched to Scenario)
                        </span>
                        <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                          {result.ai_analysis.key_drivers.map((kd, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <span className="text-indigo-500 font-bold">•</span>
                              <span>{kd}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {result.ai_analysis.retention_tactics?.length > 0 && (
                      <div>
                        <span className="text-[10px] uppercase font-bold text-slate-500 dark:text-slate-400 block mb-1">
                          Scenario Retention Tactics
                        </span>
                        <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                          {result.ai_analysis.retention_tactics.map((tactic, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <span className="text-emerald-500 font-bold">✓</span>
                              <span>{tactic}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
