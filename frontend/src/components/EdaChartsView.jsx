import React, { useState } from 'react';
import { BarChart2, Image as ImageIcon } from 'lucide-react';
import { api } from '../services/api';
import { formatMetricValue } from '../utils/formatters';
import { AdvancedSection, ErrorBanner } from './SimpleUi';

function BarChartCard({ title, subtitle, items, labelKey, valueKey }) {
  const maxVal = Math.max(...items.map((item) => item[valueKey] || 0), 1);
  return (
    <div className="bg-white border border-[#d0d7de] rounded-md p-4 space-y-3">
      <div>
        <h4 className="text-[15px] font-semibold text-[#1f2328]">{title}</h4>
        {subtitle && <p className="text-[12.5px] text-[#59636e]">{subtitle}</p>}
      </div>
      <div className="space-y-2">
        {items.map((item, idx) => {
          const val = item[valueKey] || 0;
          const pct = Math.round((val / maxVal) * 100);
          return (
            <div key={idx} className="space-y-1">
              <div className="flex justify-between text-[13px] text-[#1f2328]">
                <span className="truncate pr-2">{item[labelKey]}</span>
                <span className="font-mono text-[#59636e]">{val}</span>
              </div>
              <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-[#0D9488] rounded-full" style={{ width: `${pct}%` }} />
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

  const handleRenderChart = async () => {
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
    <div className="space-y-5">
      {(histograms.length > 0 || barCharts.length > 0) && (
        <div className="space-y-2">
          <h3 className="text-sm font-semibold text-[#1f2328]">Visual Breakdown of Columns</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {histograms.map((hist) => (
              <BarChartCard
                key={hist.column}
                title={`Value Ranges: ${hist.column}`}
                subtitle="How many records fall inside each number range."
                items={hist.bins}
                labelKey="range"
                valueKey="count"
              />
            ))}
            {barCharts.map((bar) => (
              <BarChartCard
                key={bar.column}
                title={`Top Categories: ${bar.column}`}
                subtitle="Most common groups in this column."
                items={bar.categories}
                labelKey="label"
                valueKey="count"
              />
            ))}
          </div>
        </div>
      )}

      {corrCols.length >= 2 && (
        <AdvancedSection title="How Numbers Relate to Each Other (Correlation Table)">
          <p className="text-xs text-[#59636e]">
            Values near <strong>+1</strong> mean two numbers go up together; values near{' '}
            <strong>-1</strong> mean one goes down as the other goes up.
          </p>
          <div className="overflow-x-auto">
            <table className="min-w-full text-xs">
              <thead className="border-b border-[#d0d7de]">
                <tr>
                  <th className="p-2 text-left text-[#59636e]">Column</th>
                  {corrCols.map((c) => (
                    <th key={c} className="p-2 text-right text-[#1f2328] font-mono">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#eaeef2]">
                {corrCols.map((rowCol) => (
                  <tr key={rowCol}>
                    <td className="p-2 font-mono text-[#1f2328]">{rowCol}</td>
                    {corrCols.map((colCol) => {
                      const val = corr.matrix?.[rowCol]?.[colCol];
                      const absVal = Math.abs(val || 0);
                      const bg =
                        rowCol === colCol
                          ? 'bg-[#f6f8fa] text-[#59636e]'
                          : absVal >= 0.7
                            ? val > 0
                              ? 'bg-[#dafbe1] text-[#116329]'
                              : 'bg-[#ffebe9] text-[#cf222e]'
                            : 'text-[#1f2328]';
                      return (
                        <td key={colCol} className={`p-2 text-right font-mono ${bg}`}>
                          {formatMetricValue(val)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </AdvancedSection>
      )}

      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="bg-teal-50/70 px-5 py-3.5 border-b border-teal-200 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h4 className="text-[16px] sm:text-[17px] font-semibold text-slate-900 flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-[#0D9488]" />
              5. Data Visualization — Create a Printable Chart Image
            </h4>
            <p className="text-[13px] text-slate-600 mt-0.5">
              Generate a downloadable chart image for reports or academic presentations.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={chartType}
              onChange={(e) => setChartType(e.target.value)}
              aria-label="Chart type"
              className="bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
            >
              <option value="correlation_heatmap">Relationship Heatmap</option>
              <option value="histogram">Number Distribution</option>
              <option value="bar">Category Bar Chart</option>
            </select>
            {chartType !== 'correlation_heatmap' && (
              <select
                value={chartCol || (chartType === 'bar' ? allCols[0] || '' : numericCols[0] || '')}
                onChange={(e) => setChartCol(e.target.value)}
                aria-label="Column for chart"
                className="bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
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
              onClick={handleRenderChart}
              disabled={loadingPng}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0D9488] hover:bg-teal-700 text-[13.5px] font-semibold text-white disabled:opacity-50"
            >
              <BarChart2 className="w-4 h-4" />
              {loadingPng ? 'Creating Chart...' : 'Create Chart'}
            </button>
          </div>
        </div>
        <div className="p-5 space-y-3">
          <ErrorBanner message={chartError} />
          {renderedPng ? (
            <div className="space-y-2">
              <img
                src={renderedPng}
                alt="Generated dataset chart"
                className="max-w-full h-auto rounded border border-[#d0d7de]"
              />
              <a
                href={renderedPng}
                download={`chart_${chartType}.png`}
                className="inline-block text-xs font-medium text-[#0969da] hover:underline"
              >
                Download chart image (.png)
              </a>
            </div>
          ) : (
            <p className="text-xs text-[#59636e]">
              Pick a chart style above and click &ldquo;Create Chart&rdquo; to preview and save it.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
