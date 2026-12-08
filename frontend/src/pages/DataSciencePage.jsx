import React, { useState } from 'react';
import { Play, Sparkles } from 'lucide-react';
import DatasetUploadPanel from '../components/DatasetUploadPanel';
import DataPreviewTable from '../components/DataPreviewTable';
import EdaChartsView from '../components/EdaChartsView';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { formatMetricValue } from '../utils/formatters';

export default function DataSciencePage() {
  const {
    selectedDatasetId,
    setSelectedDatasetId,
    previewData,
    edaResult,
    setEdaResult,
    refreshDatasets,
  } = usePlatform();

  const [corrMethod, setCorrMethod] = useState('pearson');
  const [missingStrategy, setMissingStrategy] = useState('auto');
  const [dropDuplicates, setDropDuplicates] = useState(true);
  const [loadingEda, setLoadingEda] = useState(false);
  const [loadingClean, setLoadingClean] = useState(false);
  const [cleanReport, setCleanReport] = useState(null);
  const [error, setError] = useState('');

  const handleRunEda = async () => {
    if (!selectedDatasetId) return;
    setError('');
    setLoadingEda(true);
    try {
      const res = await api.runEDA({
        dataset_id: selectedDatasetId,
        correlation_method: corrMethod,
        include_charts: true,
      });
      setEdaResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingEda(false);
    }
  };

  const handleCleanDataset = async () => {
    if (!selectedDatasetId) return;
    setError('');
    setLoadingClean(true);
    try {
      const res = await api.cleanDataset({
        dataset_id: selectedDatasetId,
        drop_duplicates: dropDuplicates,
        missing_strategy: missingStrategy,
      });
      setCleanReport(res);
      await refreshDatasets();
      setSelectedDatasetId(res.cleaned_dataset_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingClean(false);
    }
  };

  const numericStats = edaResult?.statistical_summary?.numeric || {};

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Data Science & Exploratory Analytics</h2>
        <p className="text-xs text-slate-400 mt-1">
          Upload datasets, preview schemas, run automated cleaning, and generate statistical EDA & plots.
        </p>
      </div>

      <DatasetUploadPanel />
      <DataPreviewTable previewData={previewData} />

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-3">
            <h3 className="text-sm font-semibold text-white">Exploratory Data Analysis</h3>
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={corrMethod}
                onChange={(e) => setCorrMethod(e.target.value)}
                className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              >
                <option value="pearson">Pearson Correlation</option>
                <option value="spearman">Spearman Correlation</option>
                <option value="kendall">Kendall Correlation</option>
              </select>
              <button
                type="button"
                onClick={handleRunEda}
                disabled={!selectedDatasetId || loadingEda}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5" />
                {loadingEda ? 'Analyzing...' : 'Run EDA'}
              </button>
            </div>
          </div>

          <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-3">
            <h3 className="text-sm font-semibold text-white">Automated Data Cleaning</h3>
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={missingStrategy}
                onChange={(e) => setMissingStrategy(e.target.value)}
                className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              >
                <option value="auto">Auto Impute (Median/Mode)</option>
                <option value="median">Median (Numeric)</option>
                <option value="mean">Mean (Numeric)</option>
                <option value="mode">Mode</option>
                <option value="drop_rows">Drop Missing Rows</option>
              </select>
              <label className="inline-flex items-center gap-1.5 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={dropDuplicates}
                  onChange={(e) => setDropDuplicates(e.target.checked)}
                  className="rounded border-slate-700 bg-slate-900"
                />
                Remove duplicates
              </label>
              <button
                type="button"
                onClick={handleCleanDataset}
                disabled={!selectedDatasetId || loadingClean}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white disabled:opacity-50"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {loadingClean ? 'Cleaning...' : 'Clean & Save'}
              </button>
            </div>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">
            {error}
          </div>
        )}

        {cleanReport && (
          <div className="p-3 rounded-lg bg-emerald-950/50 border border-emerald-700/60 text-xs text-emerald-200">
            Saved cleaned dataset{' '}
            <span className="font-mono font-semibold">{cleanReport.cleaned_dataset_id}</span> — rows:{' '}
            {cleanReport.report.rows_before} → {cleanReport.report.rows_after}, duplicates removed:{' '}
            {cleanReport.report.duplicates_removed}, missing values:{' '}
            {cleanReport.report.missing_handling?.missing_before} →{' '}
            {cleanReport.report.missing_handling?.missing_after}.
          </div>
        )}
      </div>

      {Object.keys(numericStats).length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Numeric Statistical Summary</h3>
          <div className="overflow-x-auto border border-slate-800 rounded-lg">
            <table className="min-w-full text-xs text-right">
              <thead className="bg-slate-950 text-slate-300 border-b border-slate-800">
                <tr>
                  <th className="px-3 py-2 text-left">Column</th>
                  <th className="px-3 py-2">Count</th>
                  <th className="px-3 py-2">Mean</th>
                  <th className="px-3 py-2">Std</th>
                  <th className="px-3 py-2">Min</th>
                  <th className="px-3 py-2">Median</th>
                  <th className="px-3 py-2">Max</th>
                  <th className="px-3 py-2">Skew</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {Object.entries(numericStats).map(([col, s]) => (
                  <tr key={col} className="hover:bg-slate-800/40">
                    <td className="px-3 py-2 text-left font-mono text-slate-200">{col}</td>
                    <td className="px-3 py-2 text-slate-300">{s.count}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.mean)}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.std)}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.min)}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.median)}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.max)}</td>
                    <td className="px-3 py-2 text-slate-300">{formatMetricValue(s.skewness)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <EdaChartsView datasetId={selectedDatasetId} edaResult={edaResult} />
    </div>
  );
}
