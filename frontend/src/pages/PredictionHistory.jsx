import React, { useState, useEffect } from 'react';
import {
  History,
  Search,
  Filter,
  Download,
  ChevronLeft,
  ChevronRight,
  Database
} from 'lucide-react';
import SegmentBadge from '../components/SegmentBadge';
import { api } from '../services/api';

const SEGMENTS = ['All', 'Champions', 'Potential VIP', 'Needs Attention', 'High Value At Risk', 'Low Value Risk', 'Standard / Casual'];

export default function PredictionHistory() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(25);
  const [searchId, setSearchId] = useState('');
  const [selectedSegment, setSelectedSegment] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await api.getHistory({
        customerId: searchId.trim(),
        segment: selectedSegment,
        page,
        pageSize
      });
      setRecords(res.records);
      setTotal(res.total);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [page, selectedSegment]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchHistory();
  };

  const handleExportCSV = () => {
    if (!records.length) return;
    const headers = ['id', 'customer_id', 'customer_segment', 'predicted_clv', 'churn_probability', 'recommended_action', 'prediction_timestamp'];
    const rows = records.map(r => [
      r.id,
      r.customer_id,
      r.customer_segment,
      r.predicted_clv,
      r.churn_probability,
      `"${r.recommended_action}"`,
      r.prediction_timestamp
    ]);
    const csvContent = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `retainiq_prediction_history_p${page}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const totalPages = Math.ceil(total / pageSize) || 1;

  return (
    <div className="p-8 space-y-6 max-w-7xl mx-auto">
      {/* Header and Filter Controls */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-4 transition-colors">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white tracking-tight flex items-center gap-2">
              <Database className="w-5 h-5 text-sky-500 dark:text-sky-400" />
              Previous Predictions
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Search and view previously saved customer predictions.
            </p>
          </div>

          <button
            onClick={handleExportCSV}
            disabled={!records.length}
            className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs font-semibold text-emerald-600 dark:text-emerald-400 border border-slate-300 dark:border-slate-700 transition-colors shrink-0 disabled:opacity-50"
          >
            <Download className="w-3.5 h-3.5" />
            Export Page to CSV
          </button>
        </div>

        {/* Filter Bar */}
        <div className="grid grid-cols-1 sm:grid-cols-12 gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
          <form onSubmit={handleSearchSubmit} className="sm:col-span-8 flex gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                value={searchId}
                onChange={(e) => setSearchId(e.target.value)}
                placeholder="Search Customer ID..."
                className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg pl-9 pr-3 py-2 text-xs text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 text-xs font-bold rounded-lg border border-slate-300 dark:border-slate-700 transition-colors"
            >
              Search
            </button>
          </form>

          <div className="sm:col-span-4">
            <select
              value={selectedSegment}
              onChange={(e) => {
                setSelectedSegment(e.target.value);
                setPage(1);
              }}
              className="w-full bg-slate-50 dark:bg-[#0B0F19] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-900 dark:text-white focus:outline-none focus:border-sky-500 transition-colors"
            >
              {SEGMENTS.map(s => (
                <option key={s} value={s}>{s === 'All' ? 'All Customer Groups' : s === 'High Value At Risk' ? 'Valuable Customers at Risk' : s}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* History Data Table */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-4 transition-colors">
        <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span>Showing <strong>{records.length}</strong> of <strong>{total.toLocaleString()}</strong> customer records</span>
          <span>Page {page} of {totalPages}</span>
        </div>

        {loading ? (
          <div className="py-12 flex justify-center items-center text-slate-400 text-xs">
            Loading previous predictions...
          </div>
        ) : error ? (
          <div className="py-8 text-center text-red-600 dark:text-red-400 text-xs">
            {error}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-700 dark:text-slate-300">
              <thead className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-900/60 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-3 px-4">Record ID</th>
                  <th className="py-3 px-4">Customer ID</th>
                  <th className="py-3 px-4">Customer Group</th>
                  <th className="py-3 px-4">Expected Revenue</th>
                  <th className="py-3 px-4">Risk of Leaving</th>
                  <th className="py-3 px-4">Recommended Strategy</th>
                  <th className="py-3 px-4">Date & Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60 font-mono">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/30 transition-colors">
                    <td className="py-3 px-4 text-slate-400 dark:text-slate-500">#{r.id}</td>
                    <td className="py-3 px-4 font-bold text-slate-900 dark:text-white">{r.customer_id}</td>
                    <td className="py-3 px-4 font-sans"><SegmentBadge segment={r.customer_segment} /></td>
                    <td className="py-3 px-4 text-emerald-600 dark:text-emerald-400 font-bold">${r.predicted_clv.toLocaleString()}</td>
                    <td className="py-3 px-4">
                      <span className={`font-bold ${r.churn_probability >= 50 ? 'text-red-500 dark:text-red-400' : 'text-slate-600 dark:text-slate-300'}`}>
                        {r.churn_probability}%
                      </span>
                    </td>
                    <td className="py-3 px-4 font-sans text-slate-700 dark:text-slate-200">{r.recommended_action}</td>
                    <td className="py-3 px-4 text-[11px] text-slate-500 dark:text-slate-400">
                      {new Date(r.prediction_timestamp).toLocaleDateString()} {new Date(r.prediction_timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Controls */}
        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-300 font-semibold disabled:opacity-40 border border-slate-200 dark:border-slate-700 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </button>

          <span className="text-xs text-slate-500 dark:text-slate-400">Page {page} / {totalPages}</span>

          <button
            onClick={() => setPage(p => Math.min(totalPages, p + 1))}
            disabled={page >= totalPages}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs text-slate-700 dark:text-slate-300 font-semibold disabled:opacity-40 border border-slate-200 dark:border-slate-700 transition-colors"
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
