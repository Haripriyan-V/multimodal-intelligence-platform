import React, { useState } from 'react';
import { BarChart2, Image as ImageIcon } from 'lucide-react';
import { api } from '../services/api';
import { formatMetricValue } from '../utils/formatters';

function BarChartCard({ title, items, labelKey, valueKey, color = 'bg-blue-500' }) {
  const maxVal = Math.max(...items.map((item) => item[valueKey] || 0), 1);
  return (
    <div className="bg-slate-950/60 border border-slate-800 rounded-lg p-4 space-y-3">
      <h4 className="text-sm font-medium text-white">{title}</h4>
      <div className="space-y-2">
        {items.map((item, idx) => {
          const val = item[valueKey] || 0;
          const pct = Math.round((val / maxVal) * 100);
          return (
            <div key={idx} className="space-y-1">
              <div className="flex justify-between text-xs text-slate-300">
                <span className="truncate pr-2">{item[labelKey]}</span>
                <span className="font-mono text-slate-400">{val}</span>
              </div>
              <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                <div className={`h-full ${color} rounded-full`} style={{ width: `${pct}%` }} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function EdaChartsView({ datasetId, edaResult }) {
  const [renderedPng, setRenderedPng] = useState('');
  const [chartType, setChartType] = useState('correlation_heatmap');
  const [chartCol, setChartCol] = useState('');
  const [loadingPng, setLoadingPng] = useState(false);
  const [chartError, setChartError] = useState('');

  if (!edaResult) return null;

  const charts = edaResult.charts || {};
  const histograms = charts.histograms || [];
  const barCharts = charts.bar_charts || [];
  const corr = edaResult.correlations || {};
  const corrCols = corr.columns || [];
  const numericCols = edaResult.overview?.numeric_columns || [];
  const allCols = edaResult.overview?.column_names || [];

  const handleRenderMatplotlib = async () => {
    setChartError('');
    setLoadingPng(true);
    try {
      const col = chartCol || (chartType === 'bar' ? allCols[0] : numericCols[0]);
      const res = await api.renderChart({
        dataset_id: datasetId,
        chart_type: chartType,
        column: chartType === 'correlation_heatmap' ? null : col,
      });
      setRenderedPng(`data:image/png;base64,${res.image_base64_png}`);
    } catch (err) {
      setChartError(err.message);
    } finally {
      setLoadingPng(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {histograms.map((hist) => (
          <BarChartCard
            key={hist.column}
            title={`Distribution: ${hist.column}`}
            items={hist.bins}
            labelKey="range"
            valueKey="count"
            color="bg-blue-500"
          />
        ))}
        {barCharts.map((bar) => (
          <BarChartCard
            key={bar.column}
            title={`Categories: ${bar.column}`}
            items={bar.categories}
            labelKey="label"
            valueKey="count"
            color="bg-sky-500"
          />
        ))}
      </div>

      {corrCols.length >= 2 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h4 className="text-sm font-semibold text-white flex items-center gap-2">
            <BarChart2 className="w-4 h-4 text-emerald-400" />
            Correlation Matrix ({corr.method})
          </h4>
          <div className="overflow-x-auto">
            <table className="min-w-full text-xs">
              <thead>
                <tr>
                  <th className="p-2 text-left text-slate-400">Feature</th>
                  {corrCols.map((c) => (
                    <th key={c} className="p-2 text-right text-slate-300 font-mono">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {corrCols.map((rowCol) => (
                  <tr key={rowCol}>
                    <td className="p-2 font-mono text-slate-300">{rowCol}</td>
                    {corrCols.map((colCol) => {
                      const val = corr.matrix?.[rowCol]?.[colCol];
                      const absVal = Math.abs(val || 0);
                      const bg =
                        rowCol === colCol
                          ? 'bg-slate-800 text-slate-300'
                          : absVal >= 0.7
                            ? val > 0
                              ? 'bg-emerald-900/60 text-emerald-200'
                              : 'bg-rose-900/60 text-rose-200'
                            : 'text-slate-300';
                      return (
                        <td key={colCol} className={`p-2 text-right font-mono rounded ${bg}`}>
                          {formatMetricValue(val)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h4 className="text-sm font-semibold text-white flex items-center gap-2">
            <ImageIcon className="w-4 h-4 text-indigo-400" />
            Server-Side Matplotlib Chart Renderer
          </h4>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={chartType}
              onChange={(e) => setChartType(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
            >
              <option value="correlation_heatmap">Correlation Heatmap</option>
              <option value="histogram">Histogram</option>
              <option value="bar">Category Bar Chart</option>
            </select>
            {chartType !== 'correlation_heatmap' && (
              <select
                value={chartCol || (chartType === 'bar' ? allCols[0] || '' : numericCols[0] || '')}
                onChange={(e) => setChartCol(e.target.value)}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
              >
                {(chartType === 'bar' ? allCols : numericCols).map((col) => (
                  <option key={col} value={col}>
                    {col}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={handleRenderMatplotlib}
              disabled={loadingPng}
              className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
            >
              {loadingPng ? 'Rendering...' : 'Render PNG Chart'}
            </button>
          </div>
        </div>
        {chartError && <p className="text-xs text-rose-300">{chartError}</p>}
        {renderedPng && (
          <div className="bg-white rounded-lg p-3 inline-block max-w-full">
            <img src={renderedPng} alt="Matplotlib chart" className="max-w-full h-auto rounded" />
          </div>
        )}
      </div>
    </div>
  );
}
