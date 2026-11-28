import React, { useState } from 'react';
import {
  UploadCloud,
  FileText,
  Download,
  CheckCircle2,
  AlertCircle,
  Database,
  ArrowRight,
  Info,
  Beaker
} from 'lucide-react';
import MetricCard from '../components/MetricCard';
import SegmentBadge from '../components/SegmentBadge';
import { api } from '../services/api';

// ---------------------------------------------------------------------------
// 40 synthetic demo customer records covering 6 behavioural archetypes.
// All column names and value ranges match the trained RetainIQ ML models.
// This data is entirely fictional – it is NOT real customer information.
// ---------------------------------------------------------------------------
const SAMPLE_CSV_HEADER = 'customer_id,recency_days,frequency,monetary_value,tenure_days,avg_order_value,avg_units_per_order,product_diversity,discount_dependency,avg_purchase_interval_days';

const SAMPLE_CSV_ROWS = [
  // --- High-value loyal customers (Champions) ---
  'DEMO_1001,4.0,22,11250.0,340.0,511.36,95.0,85,0.10,14.0',
  'DEMO_1002,8.0,18,8400.0,310.0,466.67,80.0,72,0.15,16.0',
  'DEMO_1003,12.0,28,14600.0,365.0,521.43,110.0,110,0.08,12.0',
  'DEMO_1004,6.0,16,7800.0,280.0,487.50,75.0,65,0.12,17.0',
  'DEMO_1005,15.0,14,6200.0,290.0,442.86,68.0,58,0.18,19.0',
  'DEMO_1006,5.0,32,18900.0,360.0,590.63,130.0,125,0.05,10.5',
  'DEMO_1007,9.0,19,9100.0,320.0,478.95,85.0,78,0.14,15.0',
  // --- High churn-risk customers ---
  'DEMO_2001,372.0,34,5400.0,374.0,158.82,51.0,21,0.35,0.0',
  'DEMO_2002,365.0,30,4900.0,370.0,163.33,48.0,19,0.38,0.0',
  'DEMO_2003,350.0,18,4800.0,360.0,266.67,65.0,48,0.40,18.0',
  'DEMO_2004,280.0,4,1800.0,320.0,450.00,40.0,25,0.55,65.0',
  'DEMO_2005,290.0,3,1200.0,310.0,400.00,35.0,20,0.60,70.0',
  'DEMO_2006,310.0,2,950.0,330.0,475.00,38.0,18,0.50,80.0',
  'DEMO_2007,370.0,28,5100.0,372.0,182.14,52.0,20,0.36,0.0',
  // --- Low-value customers ---
  'DEMO_3001,180.0,2,140.0,210.0,70.00,12.0,5,0.70,40.0',
  'DEMO_3002,220.0,1,65.0,220.0,65.00,6.0,2,0.85,0.0',
  'DEMO_3003,140.0,3,210.0,250.0,70.00,14.0,8,0.60,45.0',
  'DEMO_3004,260.0,1,45.0,260.0,45.00,4.0,2,0.90,0.0',
  'DEMO_3005,195.0,2,115.0,240.0,57.50,10.0,4,0.75,50.0',
  'DEMO_3006,165.0,3,190.0,230.0,63.33,11.0,6,0.65,38.0',
  'DEMO_3007,210.0,2,130.0,250.0,65.00,9.0,5,0.80,42.0',
  // --- New customers ---
  'DEMO_4001,8.0,1,240.0,25.0,240.00,22.0,12,0.20,0.0',
  'DEMO_4002,14.0,2,460.0,40.0,230.00,25.0,16,0.25,22.0',
  'DEMO_4003,5.0,2,520.0,30.0,260.00,28.0,18,0.15,18.0',
  'DEMO_4004,18.0,1,190.0,35.0,190.00,18.0,10,0.30,0.0',
  'DEMO_4005,6.0,3,710.0,45.0,236.67,24.0,22,0.18,15.0',
  'DEMO_4006,11.0,2,380.0,28.0,190.00,20.0,14,0.22,14.0',
  // --- Frequent buyers ---
  'DEMO_5001,25.0,5,1450.0,180.0,290.00,35.0,28,0.25,32.0',
  'DEMO_5002,30.0,4,1200.0,170.0,300.00,32.0,24,0.20,36.0',
  'DEMO_5003,20.0,6,1750.0,210.0,291.67,36.0,30,0.22,30.0',
  'DEMO_5004,35.0,4,1100.0,160.0,275.00,30.0,22,0.28,35.0',
  'DEMO_5005,22.0,5,1550.0,190.0,310.00,38.0,32,0.18,31.0',
  'DEMO_5006,28.0,6,1850.0,220.0,308.33,40.0,34,0.20,29.0',
  // --- Inactive / lapsed customers ---
  'DEMO_6001,320.0,2,180.0,340.0,90.00,15.0,7,0.65,40.0',
  'DEMO_6002,350.0,1,95.0,350.0,95.00,8.0,3,0.80,0.0',
  'DEMO_6003,290.0,3,290.0,360.0,96.67,16.0,9,0.55,35.0',
  'DEMO_6004,360.0,1,60.0,360.0,60.00,5.0,2,0.90,0.0',
  'DEMO_6005,310.0,2,220.0,350.0,110.00,14.0,6,0.60,45.0',
  'DEMO_6006,340.0,2,150.0,365.0,75.00,11.0,5,0.70,38.0',
  'DEMO_6007,305.0,3,260.0,355.0,86.67,13.0,8,0.50,32.0',
];

const FULL_SAMPLE_CSV = [SAMPLE_CSV_HEADER, ...SAMPLE_CSV_ROWS].join('\n') + '\n';

export default function BatchScoring() {
  const [file, setFile] = useState(null);
  const [saveToDb, setSaveToDb] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  // Download the full 40-record sample CSV
  const handleDownloadSampleCSV = () => {
    const blob = new Blob([FULL_SAMPLE_CSV], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retainiq_sample_customers.csv';
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError(null);
    }
  };

  const handleUploadAndScore = async () => {
    if (!file) {
      setError('Please select a CSV file first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const res = await api.batchPredict(file, saveToDb);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExportCSV = () => {
    if (!result || !result.records) return;
    const headers = ['customer_id', 'customer_segment', 'predicted_clv', 'churn_probability', 'recommended_action', 'recency_days', 'frequency', 'monetary_value'];
    const rows = result.records.map(r => [
      r.customer_id,
      r.customer_segment,
      r.predicted_clv,
      r.churn_probability,
      `"${r.recommended_action}"`,
      r.recency_days,
      r.frequency,
      r.monetary_value
    ]);
    const csvContent = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retainiq_batch_scored.csv';
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">

      {/* ============================================================ */}
      {/* 1. SAMPLE DATASET – prominently placed above the upload zone */}
      {/* ============================================================ */}
      <div className="bg-sky-50 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-500/30 rounded-xl p-6 shadow-sm dark:shadow-xl transition-colors space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="p-2.5 rounded-lg bg-sky-500/15 text-sky-600 dark:text-sky-400 shrink-0 mt-0.5">
              <Beaker className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">
                Try It with Sample Data
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed max-w-xl">
                New to RetainIQ? Download our ready-made sample CSV containing <strong>40 synthetic customer records</strong> that
                cover different customer types — high-value loyal buyers, at-risk customers, new customers, frequent shoppers,
                low-value accounts, and inactive users. Upload it below to see how the analysis works.
              </p>
            </div>
          </div>

          <button
            onClick={handleDownloadSampleCSV}
            className="flex items-center gap-2.5 px-5 py-2.5 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 text-xs font-bold shadow-md shadow-sky-500/20 transition-colors shrink-0"
          >
            <Download className="w-4 h-4" />
            Download Sample CSV
          </button>
        </div>

        {/* Info callout */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-white/60 dark:bg-slate-900/40 border border-sky-200/60 dark:border-sky-500/15 transition-colors">
          <Info className="w-4 h-4 text-sky-500 dark:text-sky-400 shrink-0 mt-0.5" />
          <p className="text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
            <strong className="text-slate-700 dark:text-slate-300">This is synthetic demo data</strong> — it does not contain real customer information.
            Use it to explore RetainIQ's predictions, segments, and recommended actions.
            To avoid mixing demo results with your real data, make sure the
            <strong className="text-slate-700 dark:text-slate-300"> "Save analyzed results into database"</strong> checkbox below stays unchecked when testing with this file.
          </p>
        </div>
      </div>

      {/* ============================================================ */}
      {/* 2. UPLOAD & ANALYZE CARD                                     */}
      {/* ============================================================ */}
      <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-8 shadow-sm dark:shadow-xl transition-colors">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 pb-6 border-b border-slate-200 dark:border-slate-800">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white tracking-tight">Analyze Multiple Customers</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Upload a customer CSV file to estimate revenue, calculate leaving risk, and assign next steps for multiple customers at once.
            </p>
          </div>
        </div>

        {/* Drag & Drop Zone */}
        <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 hover:border-sky-500/50 rounded-xl p-8 text-center bg-slate-50 dark:bg-[#0B0F19]/50 transition-colors">
          <UploadCloud className="w-12 h-12 text-slate-400 dark:text-slate-500 mx-auto mb-3" />
          <p className="text-sm font-semibold text-slate-900 dark:text-white mb-1">
            {file ? file.name : 'Select or drag & drop customer CSV file'}
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
            Supports CSV files containing customer transaction records. Need a file to test? Download the sample CSV above.
          </p>

          <input
            type="file"
            accept=".csv"
            id="csv-file-input"
            onChange={handleFileChange}
            className="hidden"
          />
          <label
            htmlFor="csv-file-input"
            className="cursor-pointer inline-flex items-center gap-2 px-5 py-2.5 bg-slate-200 hover:bg-slate-300 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-white rounded-lg text-xs font-bold transition-colors"
          >
            <FileText className="w-4 h-4 text-sky-500 dark:text-sky-400" />
            Choose File
          </label>
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={saveToDb}
              onChange={(e) => setSaveToDb(e.target.checked)}
              className="rounded bg-slate-100 dark:bg-slate-800 border-slate-300 dark:border-slate-700 text-sky-500 focus:ring-0"
            />
            <span>Save analyzed results into database</span>
            {!saveToDb && (
              <span className="ml-1.5 text-[10px] font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-200 dark:border-emerald-500/20">
                Safe for demo data
              </span>
            )}
          </label>

          <button
            onClick={handleUploadAndScore}
            disabled={!file || loading}
            className="px-6 py-2.5 bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white font-bold rounded-lg text-xs shadow-md shadow-sky-500/20 transition-all disabled:opacity-50 flex items-center gap-2"
          >
            {loading ? 'Analyzing Customers...' : 'Analyze Customers'}
          </button>
        </div>

        {error && (
          <div className="mt-4 p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* ============================================================ */}
      {/* 3. RESULTS SECTION                                           */}
      {/* ============================================================ */}
      {result && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <MetricCard
              title="Total Customers Analyzed"
              value={result.total_scored.toLocaleString()}
              subtitle="Customers in uploaded file"
              borderColor="border-sky-500/30"
              accentColor="text-sky-500 dark:text-sky-400"
            />
            <MetricCard
              title="Expected Revenue (Next 6 Months)"
              value={`$${Math.round(result.total_predicted_clv).toLocaleString()}`}
              subtitle="Total estimated revenue"
              borderColor="border-emerald-500/30"
              accentColor="text-emerald-500 dark:text-emerald-400"
            />
            <MetricCard
              title="Average Leaving Risk"
              value={`${result.avg_churn_risk}%`}
              subtitle="Average customer risk score"
              borderColor="border-amber-500/30"
              accentColor="text-amber-500 dark:text-amber-400"
            />
            <MetricCard
              title="Valuable Customers at Risk"
              value={result.high_risk_count.toLocaleString()}
              subtitle="Need immediate attention"
              borderColor="border-red-500/30"
              accentColor="text-red-500 dark:text-red-400"
            />
          </div>

          {/* Table View */}
          <div className="bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm dark:shadow-xl space-y-4 transition-colors">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Customer Results</h2>
                {result.normalization_stats && (
                  <span className="text-[11px] font-medium text-sky-700 dark:text-sky-300 bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800 px-2.5 py-1 rounded-md flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-sky-500 animate-pulse"></span>
                    AI Matched & Telemetry Verified
                  </span>
                )}
              </div>
              <button
                onClick={handleExportCSV}
                className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-500/15 hover:bg-emerald-100 dark:hover:bg-emerald-500/25 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/30 text-xs font-bold transition-colors"
              >
                <Download className="w-3.5 h-3.5" />
                Export Results as CSV
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-700 dark:text-slate-300">
                <thead className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-900/60 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Customer ID</th>
                    <th className="py-3 px-4">Customer Group</th>
                    <th className="py-3 px-4">Expected Revenue</th>
                    <th className="py-3 px-4">Risk of Leaving</th>
                    <th className="py-3 px-4">Recommended Strategy</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60 font-mono">
                  {result.records.map((r) => (
                    <tr key={r.customer_id} className="hover:bg-slate-50 dark:hover:bg-slate-800/30 transition-colors">
                      <td className="py-3 px-4 font-bold text-slate-900 dark:text-white">{r.customer_id}</td>
                      <td className="py-3 px-4 font-sans"><SegmentBadge segment={r.customer_segment} /></td>
                      <td className="py-3 px-4 text-emerald-600 dark:text-emerald-400 font-bold">${r.predicted_clv.toLocaleString()}</td>
                      <td className="py-3 px-4">
                        <span className={`font-bold ${r.churn_probability >= 50 ? 'text-red-500 dark:text-red-400' : 'text-slate-600 dark:text-slate-300'}`}>
                          {r.churn_probability}%
                        </span>
                      </td>
                      <td className="py-3 px-4 font-sans text-slate-700 dark:text-slate-200">{r.recommended_action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
