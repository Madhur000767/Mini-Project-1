import React, { useState, useEffect } from 'react';
import {
  Filter,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  DollarSign,
  TrendingUp,
  Clock,
  ShoppingBag,
  AlertCircle,
  Sparkles,
  Info,
  X,
  Eye,
  SlidersHorizontal,
  Layers,
  CheckCircle2
} from 'lucide-react';
import SegmentBadge from '../components/SegmentBadge';
import MetricCard from '../components/MetricCard';
import { api } from '../services/api';

const SEGMENTS = [
  { value: 'All', label: 'All Customer Groups' },
  { value: 'Champions', label: '👑 Champions' },
  { value: 'Potential VIP', label: '⭐ Potential VIP' },
  { value: 'High Value At Risk', label: '🚨 Valuable Customers at Risk' },
  { value: 'Needs Attention', label: '⚠️ Needs Attention' },
  { value: 'Low Value Risk', label: '📉 Low Value Risk' },
  { value: 'Standard / Casual', label: '☕ Standard / Casual' },
];

const CHURN_TIERS = [
  { value: 'All', label: 'All Risk Levels' },
  { value: 'Low', label: 'Low Risk (< 35%)' },
  { value: 'Medium', label: 'Medium Risk (35% - 50%)' },
  { value: 'High', label: 'High Risk (≥ 50%)' },
  { value: 'Custom', label: 'Custom Range (%)' },
];

const INITIAL_FILTERS = {
  segment: 'All',
  churnTier: 'All',
  minChurn: '',
  maxChurn: '',
  minClv: '',
  maxClv: '',
  minRecency: '',
  maxRecency: '',
  minFrequency: '',
  maxFrequency: '',
};

export default function CustomerLookup() {
  const [filterDraft, setFilterDraft] = useState(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(INITIAL_FILTERS);
  const [customers, setCustomers] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Groq AI Smart Filter State
  const [aiQuery, setAiQuery] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiFilterExplanation, setAiFilterExplanation] = useState(null);

  // Selected customer for modal detail view
  const [selectedCustomerId, setSelectedCustomerId] = useState(null);
  const [customerDetail, setCustomerDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Fetch customers matching applied filters
  const fetchFilteredCustomers = async (targetFilters = appliedFilters, targetPage = page, targetPageSize = pageSize) => {
    try {
      setLoading(true);
      setError(null);

      const payload = {
        page: targetPage,
        pageSize: targetPageSize,
        segment: targetFilters.segment,
        minClv: targetFilters.minClv,
        maxClv: targetFilters.maxClv,
        minRecency: targetFilters.minRecency,
        maxRecency: targetFilters.maxRecency,
        minFrequency: targetFilters.minFrequency,
        maxFrequency: targetFilters.maxFrequency,
      };

      if (targetFilters.churnTier === 'Custom') {
        payload.minChurn = targetFilters.minChurn;
        payload.maxChurn = targetFilters.maxChurn;
      } else {
        payload.churnTier = targetFilters.churnTier;
      }

      const res = await api.getCustomers(payload);
      setCustomers(res.customers || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(err.message || 'Failed to load customers');
      setCustomers([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  };

  // Initial load
  useEffect(() => {
    fetchFilteredCustomers(appliedFilters, page, pageSize);
  }, [page, pageSize, appliedFilters]);

  // Handle Apply Filters button
  const handleApplyFilters = (e) => {
    if (e) e.preventDefault();
    setPage(1);
    setAppliedFilters({ ...filterDraft });
  };

  // Handle Reset Filters button
  const handleResetFilters = () => {
    setFilterDraft(INITIAL_FILTERS);
    setAppliedFilters(INITIAL_FILTERS);
    setAiFilterExplanation(null);
    setPage(1);
  };

  // Handle Groq AI Smart Filter
  const handleAiFilter = async (queryText = aiQuery) => {
    if (!queryText || !queryText.trim()) return;
    try {
      setAiLoading(true);
      setError(null);
      const res = await api.parseAiFilter(queryText.trim());
      const f = res.filter || {};

      const newDraft = {
        segment: f.segment || 'All',
        churnTier: f.churn_tier || 'All',
        minChurn: f.min_churn !== null && f.min_churn !== undefined ? f.min_churn : '',
        maxChurn: f.max_churn !== null && f.max_churn !== undefined ? f.max_churn : '',
        minClv: f.min_clv !== null && f.min_clv !== undefined ? f.min_clv : '',
        maxClv: f.max_clv !== null && f.max_clv !== undefined ? f.max_clv : '',
        minRecency: f.min_recency !== null && f.min_recency !== undefined ? f.min_recency : '',
        maxRecency: f.max_recency !== null && f.max_recency !== undefined ? f.max_recency : '',
        minFrequency: f.min_frequency !== null && f.min_frequency !== undefined ? f.min_frequency : '',
        maxFrequency: f.max_frequency !== null && f.max_frequency !== undefined ? f.max_frequency : '',
      };

      if (f.min_churn !== null || f.max_churn !== null) {
        newDraft.churnTier = 'Custom';
      }

      setFilterDraft(newDraft);
      setAppliedFilters(newDraft);
      setAiFilterExplanation(f.explanation || 'Filtered using Groq AI precision analysis.');
      setPage(1);
    } catch (err) {
      console.error('Groq AI filter error:', err);
      setError(err.message || 'Groq AI filter error');
    } finally {
      setAiLoading(false);
    }
  };

  const handleClearAiFilter = () => {
    setAiQuery('');
    setAiFilterExplanation(null);
    handleResetFilters();
  };

  // Load customer detail for modal
  const handleOpenDetail = async (cid) => {
    try {
      setSelectedCustomerId(cid);
      setDetailLoading(true);
      const detail = await api.getCustomerDetail(cid);
      setCustomerDetail(detail);
    } catch (err) {
      console.error('Failed to load customer detail:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleCloseDetail = () => {
    setSelectedCustomerId(null);
    setCustomerDetail(null);
  };

  const totalPages = Math.ceil(total / pageSize) || 1;

  // Count active non-default filters
  const activeFilterPills = [];
  if (appliedFilters.segment && appliedFilters.segment !== 'All') {
    const s = SEGMENTS.find(item => item.value === appliedFilters.segment);
    activeFilterPills.push({ label: `Group: ${s ? s.label : appliedFilters.segment}`, key: 'segment' });
  }
  if (appliedFilters.churnTier && appliedFilters.churnTier !== 'All') {
    if (appliedFilters.churnTier === 'Custom') {
      const minText = appliedFilters.minChurn ? `${appliedFilters.minChurn}%` : '0%';
      const maxText = appliedFilters.maxChurn ? `${appliedFilters.maxChurn}%` : '100%';
      activeFilterPills.push({ label: `Risk: ${minText} - ${maxText}`, key: 'churnTier' });
    } else {
      activeFilterPills.push({ label: `Risk: ${appliedFilters.churnTier}`, key: 'churnTier' });
    }
  }
  if (appliedFilters.minClv || appliedFilters.maxClv) {
    const minText = appliedFilters.minClv ? `$${appliedFilters.minClv}` : '$0';
    const maxText = appliedFilters.maxClv ? `$${appliedFilters.maxClv}` : '∞';
    activeFilterPills.push({ label: `CLV: ${minText} - ${maxText}`, key: 'clv' });
  }
  if (appliedFilters.minRecency || appliedFilters.maxRecency) {
    const minText = appliedFilters.minRecency ? `${appliedFilters.minRecency}d` : '0d';
    const maxText = appliedFilters.maxRecency ? `${appliedFilters.maxRecency}d` : '∞';
    activeFilterPills.push({ label: `Recency: ${minText} - ${maxText}`, key: 'recency' });
  }
  if (appliedFilters.minFrequency || appliedFilters.maxFrequency) {
    const minText = appliedFilters.minFrequency ? `${appliedFilters.minFrequency}` : '1';
    const maxText = appliedFilters.maxFrequency ? `${appliedFilters.maxFrequency}` : '∞';
    activeFilterPills.push({ label: `Orders: ${minText} - ${maxText}`, key: 'frequency' });
  }

  const getPriorityBadgeClass = (priority) => {
    switch (priority) {
      case 'Urgent':
        return 'bg-red-500/15 text-red-700 dark:text-red-400 border-red-500/30';
      case 'High':
        return 'bg-amber-500/15 text-amber-700 dark:text-amber-400 border-amber-500/30';
      case 'Medium':
        return 'bg-blue-500/15 text-blue-700 dark:text-blue-400 border-blue-500/30';
      case 'Low':
      default:
        return 'bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/30';
    }
  };

  return (
    <div className="p-8 space-y-6 max-w-7xl mx-auto">
      {/* 0. Groq AI Smart Precision Filter Bar */}
      <div className="bg-gradient-to-r from-sky-500/10 via-indigo-500/10 to-purple-500/10 border border-sky-500/30 dark:border-indigo-500/30 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-sky-500 animate-pulse" />
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Groq AI Precision Filter & Analysis
            </h3>
            <span className="text-[10px] font-bold tracking-wider uppercase px-2 py-0.5 rounded-full bg-sky-500/20 text-sky-700 dark:text-sky-300 border border-sky-500/30">
              Qwen-27B / LPU
            </span>
          </div>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Ask in plain English — Groq matches and filters exact database criteria
          </span>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAiFilter();
          }}
          className="flex flex-col sm:flex-row items-center gap-3"
        >
          <div className="relative flex-1 w-full">
            <input
              type="text"
              value={aiQuery}
              onChange={(e) => setAiQuery(e.target.value)}
              placeholder="e.g. 'Show valuable customers at risk with spend over $1,000' or 'Inactive frequent buyers'..."
              className="w-full bg-white dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg pl-3 pr-8 py-2.5 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 dark:focus:border-sky-400 transition-colors shadow-inner"
            />
            {aiQuery && (
              <button
                type="button"
                onClick={() => setAiQuery('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <button
            type="submit"
            disabled={aiLoading || !aiQuery.trim()}
            className="w-full sm:w-auto px-5 py-2.5 rounded-lg bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white font-bold text-xs shadow-md shadow-sky-500/20 transition-all flex items-center justify-center gap-2 disabled:opacity-50 shrink-0"
          >
            <Sparkles className="w-4 h-4" />
            {aiLoading ? 'Groq AI Parsing...' : 'Filter with Groq AI'}
          </button>
        </form>

        {/* Quick prompt suggestions */}
        <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Try asking:</span>
          {[
            'High Value at Risk with spend > $1,000',
            'Inactive customers with 60+ days recency',
            'Champions with low churn risk (< 35%)',
            'Frequent buyers with 5+ orders'
          ].map((promptText, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => {
                setAiQuery(promptText);
                handleAiFilter(promptText);
              }}
              className="text-[11px] px-2.5 py-1 rounded-md bg-white/70 dark:bg-slate-800/70 hover:bg-white dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 transition-colors"
            >
              {promptText}
            </button>
          ))}
        </div>

        {/* AI Filter explanation badge if active */}
        {aiFilterExplanation && (
          <div className="flex items-center justify-between p-3 rounded-lg bg-sky-500/10 border border-sky-500/30 text-sky-800 dark:text-sky-300 text-xs mt-2">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-sky-500 shrink-0" />
              <span><strong>Groq AI Analysis:</strong> {aiFilterExplanation}</span>
            </div>
            <button
              type="button"
              onClick={handleClearAiFilter}
              className="text-xs text-slate-500 dark:text-slate-400 hover:text-red-500 ml-3 underline shrink-0 font-medium"
            >
              Clear AI Filter
            </button>
          </div>
        )}
      </div>

      {/* 1. Filter Control Panel */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl transition-colors space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20">
              <SlidersHorizontal className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white tracking-tight">
                Customer Filter & Segment Explorer
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Explore and filter customer accounts across behavioral signals, churn risk, and expected revenue.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold px-3 py-1.5 rounded-full bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20">
              {total.toLocaleString()} Matching Customers
            </span>
          </div>
        </div>

        {/* Filter Input Grid */}
        <form onSubmit={handleApplyFilters} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {/* Filter 1: Customer Segment */}
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-sky-500" />
                Customer Group
              </label>
              <select
                value={filterDraft.segment}
                onChange={(e) => setFilterDraft(prev => ({ ...prev, segment: e.target.value }))}
                className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-sky-500 transition-colors"
              >
                {SEGMENTS.map(s => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </div>

            {/* Filter 2: Churn Risk Tier */}
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <TrendingUp className="w-3.5 h-3.5 text-amber-500" />
                Risk of Leaving
              </label>
              <select
                value={filterDraft.churnTier}
                onChange={(e) => setFilterDraft(prev => ({ ...prev, churnTier: e.target.value }))}
                className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-sky-500 transition-colors"
              >
                {CHURN_TIERS.map(t => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>

            {/* Filter 3: Expected CLV */}
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <DollarSign className="w-3.5 h-3.5 text-emerald-500" />
                Expected Revenue ($)
              </label>
              <div className="grid grid-cols-2 gap-1.5">
                <input
                  type="number"
                  min="0"
                  placeholder="Min $"
                  value={filterDraft.minClv}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, minClv: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Max $"
                  value={filterDraft.maxClv}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, maxClv: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>
            </div>

            {/* Filter 4: Recency (Days since last purchase) */}
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-sky-400" />
                Days Since Last Order
              </label>
              <div className="grid grid-cols-2 gap-1.5">
                <input
                  type="number"
                  min="0"
                  placeholder="Min d"
                  value={filterDraft.minRecency}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, minRecency: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Max d"
                  value={filterDraft.maxRecency}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, maxRecency: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>
            </div>

            {/* Filter 5: Frequency (Total Purchases) */}
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <ShoppingBag className="w-3.5 h-3.5 text-indigo-400" />
                Total Orders Made
              </label>
              <div className="grid grid-cols-2 gap-1.5">
                <input
                  type="number"
                  min="1"
                  placeholder="Min"
                  value={filterDraft.minFrequency}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, minFrequency: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
                <input
                  type="number"
                  min="1"
                  placeholder="Max"
                  value={filterDraft.maxFrequency}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, maxFrequency: e.target.value }))}
                  className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>
            </div>
          </div>

          {/* Optional: Custom Churn Range Subrow when 'Custom' is selected */}
          {filterDraft.churnTier === 'Custom' && (
            <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 flex flex-wrap items-center gap-3">
              <span className="text-xs font-semibold text-amber-700 dark:text-amber-400">
                Custom Leaving Risk Range:
              </span>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  min="0"
                  max="100"
                  placeholder="Min % (e.g. 20)"
                  value={filterDraft.minChurn}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, minChurn: e.target.value }))}
                  className="w-32 bg-white dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-900 dark:text-white"
                />
                <span className="text-xs text-slate-400">to</span>
                <input
                  type="number"
                  min="0"
                  max="100"
                  placeholder="Max % (e.g. 60)"
                  value={filterDraft.maxChurn}
                  onChange={(e) => setFilterDraft(prev => ({ ...prev, maxChurn: e.target.value }))}
                  className="w-32 bg-white dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-900 dark:text-white"
                />
              </div>
            </div>
          )}

          {/* Action Buttons & Filter Summary */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
            {/* Active filter tags */}
            <div className="flex flex-wrap items-center gap-1.5">
              {activeFilterPills.length > 0 ? (
                <>
                  <span className="text-[11px] font-semibold text-slate-400 mr-1">Active Filters:</span>
                  {activeFilterPills.map((pill, idx) => (
                    <span
                      key={idx}
                      className="px-2.5 py-1 rounded-md text-[11px] font-medium bg-sky-50 dark:bg-sky-500/10 text-sky-700 dark:text-sky-300 border border-sky-200 dark:border-sky-500/20"
                    >
                      {pill.label}
                    </span>
                  ))}
                </>
              ) : (
                <span className="text-[11px] text-slate-400 italic">Showing all customers without filters</span>
              )}
            </div>

            {/* Filter buttons */}
            <div className="flex items-center gap-2.5 ml-auto">
              <button
                type="button"
                onClick={handleResetFilters}
                className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-300 border border-slate-300 dark:border-slate-700 transition-colors flex items-center gap-1.5"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Reset Filters
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 text-xs font-bold shadow-md shadow-sky-500/20 transition-colors flex items-center gap-1.5 disabled:opacity-50"
              >
                <Filter className="w-3.5 h-3.5" />
                {loading ? 'Filtering...' : 'Apply Filters'}
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* 2. Customer Results Table */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-4 transition-colors">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-500 dark:text-slate-400">
          <span>
            Showing <strong>{customers.length}</strong> of <strong>{total.toLocaleString()}</strong> matching accounts
          </span>
          <div className="flex items-center gap-3">
            <span className="text-slate-400">Rows per page:</span>
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value));
                setPage(1);
              }}
              className="bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-md px-2 py-1 text-xs text-slate-900 dark:text-white"
            >
              <option value="10">10</option>
              <option value="25">25</option>
              <option value="50">50</option>
              <option value="100">100</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="py-16 text-center text-slate-400 text-xs">
            Filtering and scoring customers from database...
          </div>
        ) : customers.length === 0 ? (
          <div className="py-16 text-center space-y-3">
            <div className="w-12 h-12 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-400 flex items-center justify-center mx-auto">
              <Filter className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">No customers match the selected criteria</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
              Try adjusting your filter thresholds or click "Reset Filters" to explore the full customer base.
            </p>
            <button
              onClick={handleResetFilters}
              className="px-4 py-2 rounded-lg bg-sky-500 text-slate-950 font-bold text-xs hover:bg-sky-400 transition-colors"
            >
              Reset All Filters
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-700 dark:text-slate-300">
              <thead className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-900/60 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-3 px-4">Customer ID</th>
                  <th className="py-3 px-4">Customer Segment</th>
                  <th className="py-3 px-4">Predicted CLV</th>
                  <th className="py-3 px-4">Churn Probability</th>
                  <th className="py-3 px-4">Recency</th>
                  <th className="py-3 px-4">Frequency</th>
                  <th className="py-3 px-4">Recommended Action</th>
                  <th className="py-3 px-4">Priority</th>
                  <th className="py-3 px-4 text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60 font-mono">
                {customers.map((c) => (
                  <tr
                    key={c.customer_id}
                    className="hover:bg-slate-50 dark:hover:bg-slate-800/30 transition-colors"
                  >
                    <td className="py-3 px-4 font-bold text-slate-900 dark:text-white">
                      #{c.customer_id}
                    </td>
                    <td className="py-3 px-4 font-sans">
                      <SegmentBadge segment={c.customer_segment} />
                    </td>
                    <td className="py-3 px-4 text-emerald-600 dark:text-emerald-400 font-bold">
                      ${c.predicted_clv.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-4 font-bold">
                      <span className={
                        c.churn_probability >= 50
                          ? 'text-red-500 dark:text-red-400'
                          : c.churn_probability >= 35
                          ? 'text-amber-500 dark:text-amber-400'
                          : 'text-emerald-500 dark:text-emerald-400'
                      }>
                        {c.churn_probability}%
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-700 dark:text-slate-300">
                      {c.recency_days} days
                    </td>
                    <td className="py-3 px-4 text-slate-700 dark:text-slate-300">
                      {c.frequency} orders
                    </td>
                    <td className="py-3 px-4 font-sans text-slate-800 dark:text-slate-200 max-w-xs truncate" title={c.recommended_action}>
                      {c.recommended_action}
                    </td>
                    <td className="py-3 px-4 font-sans">
                      <span className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded border ${getPriorityBadgeClass(c.priority)}`}>
                        {c.priority}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-sans text-center">
                      <button
                        onClick={() => handleOpenDetail(c.customer_id)}
                        className="p-1.5 rounded-md bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-sky-600 dark:text-sky-400 transition-colors"
                        title="View Customer Playbook"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* 3. Pagination Controls */}
        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1 || loading}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-300 font-semibold disabled:opacity-40 border border-slate-200 dark:border-slate-700 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </button>

          <span className="text-xs text-slate-500 dark:text-slate-400">
            Page {page} of {totalPages}
          </span>

          <button
            onClick={() => setPage(p => Math.min(totalPages, p + 1))}
            disabled={page >= totalPages || loading}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-300 font-semibold disabled:opacity-40 border border-slate-200 dark:border-slate-700 transition-colors"
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* 4. Customer Detail Modal (Quick View from table) */}
      {selectedCustomerId && (
        <div className="fixed inset-0 z-50 bg-slate-900/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-2xl max-w-3xl w-full p-6 shadow-2xl space-y-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-3">
                <span className="text-base font-bold text-slate-900 dark:text-white">
                  Customer Profile: #{selectedCustomerId}
                </span>
                {customerDetail && <SegmentBadge segment={customerDetail.customer_segment} />}
              </div>
              <button
                onClick={handleCloseDetail}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-white transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {detailLoading ? (
              <div className="py-12 text-center text-xs text-slate-400">
                Loading customer details...
              </div>
            ) : customerDetail ? (
              <div className="space-y-6">
                {/* Score Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <MetricCard
                    title="Expected Revenue (6M)"
                    value={`$${customerDetail.predicted_clv.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
                    subtitle="Predicted customer value"
                    icon={DollarSign}
                    borderColor="border-emerald-500/30"
                    accentColor="text-emerald-500 dark:text-emerald-400"
                  />
                  <MetricCard
                    title="Risk of Leaving"
                    value={`${customerDetail.churn_probability}%`}
                    subtitle={
                      customerDetail.churn_probability >= 50
                        ? 'High churn probability'
                        : customerDetail.churn_probability >= 35
                        ? 'Moderate retention risk'
                        : 'Low retention risk'
                    }
                    icon={TrendingUp}
                    borderColor={customerDetail.churn_probability >= 50 ? 'border-red-500/40' : 'border-amber-500/30'}
                    accentColor={customerDetail.churn_probability >= 50 ? 'text-red-500 dark:text-red-400' : 'text-amber-500 dark:text-amber-400'}
                  />
                  <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 flex flex-col justify-between">
                    <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase">Priority Status</span>
                    <span className={`text-base font-bold my-1 uppercase ${customerDetail.priority === 'Urgent' ? 'text-red-500' : 'text-sky-500'}`}>
                      {customerDetail.priority} Priority
                    </span>
                    <span className="text-[11px] text-slate-400">Channel: {customerDetail.recommended_channel}</span>
                  </div>
                </div>

                {/* Recommended Next Step */}
                <div className="p-5 rounded-xl bg-sky-50 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/30 space-y-2">
                  <div className="flex items-center gap-2 text-sky-600 dark:text-sky-400">
                    <Sparkles className="w-4 h-4" />
                    <h4 className="text-sm font-bold">Recommended Step: {customerDetail.recommended_action}</h4>
                  </div>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed font-medium">
                    {customerDetail.action_tactics || customerDetail.action_explanation}
                  </p>
                </div>

                {/* Groq AI Deep Analysis */}
                {customerDetail.ai_analysis && (
                  <div className="p-5 rounded-xl bg-gradient-to-br from-indigo-500/10 via-purple-500/10 to-sky-500/10 border border-indigo-500/30 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400">
                        <Sparkles className="w-4 h-4 animate-pulse" />
                        <h4 className="text-xs font-bold uppercase tracking-wider">Groq AI Retention Diagnosis</h4>
                      </div>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-700 dark:text-indigo-300 font-bold uppercase border border-indigo-500/30">
                        Risk: {customerDetail.ai_analysis.churn_risk_level || 'Validated'}
                      </span>
                    </div>

                    <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed font-medium">
                      {customerDetail.ai_analysis.executive_summary}
                    </p>

                    {customerDetail.ai_analysis.key_drivers?.length > 0 && (
                      <div className="pt-1">
                        <span className="text-[10px] uppercase font-bold text-slate-500 dark:text-slate-400 block mb-1">
                          Key Risk Drivers (Matched to Telemetry)
                        </span>
                        <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                          {customerDetail.ai_analysis.key_drivers.map((driver, idx) => (
                            <li key={idx} className="flex items-start gap-2">
                              <span className="text-indigo-500 font-bold">•</span>
                              <span>{driver}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {customerDetail.ai_analysis.retention_tactics?.length > 0 && (
                      <div className="pt-1">
                        <span className="text-[10px] uppercase font-bold text-slate-500 dark:text-slate-400 block mb-1">
                          Action Tactics & Strategy
                        </span>
                        <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                          {customerDetail.ai_analysis.retention_tactics.map((tactic, idx) => (
                            <li key={idx} className="flex items-start gap-2">
                              <span className="text-emerald-500 font-bold">✓</span>
                              <span>{tactic}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {customerDetail.ai_analysis.channel_strategy && (
                      <div className="pt-2 border-t border-indigo-500/20 text-[11px] text-slate-500 dark:text-slate-400">
                        <strong className="text-slate-700 dark:text-slate-300">Outreach Channel: </strong>
                        {customerDetail.ai_analysis.channel_strategy}
                      </div>
                    )}
                  </div>
                )}

                {/* Historical Behavioral Signals */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                    Customer Activity Signals
                  </h4>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                      <span className="text-[10px] text-slate-400 uppercase">Days Since Last Order</span>
                      <p className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                        {customerDetail.features?.recency_days ?? 0} days
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                      <span className="text-[10px] text-slate-400 uppercase">Total Orders</span>
                      <p className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                        {customerDetail.features?.frequency ?? 0}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                      <span className="text-[10px] text-slate-400 uppercase">Total Spent</span>
                      <p className="text-sm font-bold text-emerald-600 dark:text-emerald-400 mt-1">
                        ${(customerDetail.features?.monetary_value ?? 0).toLocaleString()}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                      <span className="text-[10px] text-slate-400 uppercase">Avg Spent Per Order</span>
                      <p className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                        ${(customerDetail.features?.avg_order_value ?? 0).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="text-[11px] text-slate-400 leading-relaxed border-t border-slate-200 dark:border-slate-800 pt-3">
                  <strong className="text-slate-600 dark:text-slate-300">Why this was chosen: </strong>
                  {customerDetail.action_explanation}
                </div>
              </div>
            ) : null}

            <div className="flex justify-end pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                onClick={handleCloseDetail}
                className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-300 transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
