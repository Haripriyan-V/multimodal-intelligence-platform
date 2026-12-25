import React, { useState } from 'react';
import {
  BarChart3,
  Download,
  Loader2,
  Play,
  SlidersHorizontal,
  Sparkles,
  Wrench,
} from 'lucide-react';
import DatasetUploadPanel from '../components/DatasetUploadPanel';
import DataPreviewTable from '../components/DataPreviewTable';
import EdaChartsView from '../components/EdaChartsView';
import {
  AdvancedSection,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';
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
  const [outlierStrategy, setOutlierStrategy] = useState('');
  const [dropDuplicates, setDropDuplicates] = useState(true);
  const [loadingEda, setLoadingEda] = useState(false);
  const [loadingClean, setLoadingClean] = useState(false);
  const [cleanReport, setCleanReport] = useState(null);

  const [scaling, setScaling] = useState('standard');
  const [encoding, setEncoding] = useState('onehot');
  const [extractDates, setExtractDates] = useState(true);
  const [loadingEngineer, setLoadingEngineer] = useState(false);
  const [engineerResult, setEngineerResult] = useState(null);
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
        outlier_strategy: outlierStrategy || null,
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

  const handleEngineerFeatures = async () => {
    if (!selectedDatasetId) return;
    setError('');
    setLoadingEngineer(true);
    try {
      const res = await api.engineerFeatures({
        dataset_id: selectedDatasetId,
        scaling,
        encoding,
        extract_dates: extractDates,
      });
      setEngineerResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingEngineer(false);
    }
  };

  const numericStats = edaResult?.statistical_summary?.numeric || {};
  const missingReport = edaResult?.missing_values || null;
  const outliersCount = Object.values(edaResult?.outliers || {}).filter(
    (info) => (info?.outlier_count || 0) > 0
  ).length;

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="data-science"
        icon={BarChart3}
        badge="Data Science Studio"
        title="Understand Your Data (Data Science)"
        description="Explore your spreadsheet to discover patterns, clean missing information, prepare features, and create charts."
        example="Upload a monthly sales spreadsheet to spot blank cells, remove repeated rows, and inspect averages."
        helpText="Start with any CSV or Excel (.xlsx, .xls) file below."
        guide={{
          what: 'A full Data Science toolkit for collection, cleaning, EDA, feature prep, and charts.',
          why: 'Clean, well-understood data prevents biased charts and unreliable predictions.',
          input: 'Pick a sample dataset or upload your own CSV / Excel file.',
          process: 'Computes real missingness, IQR outliers, correlations, and transformed features.',
          result: 'View plain-English discoveries, summary tables, charts, and download clean CSVs.',
        }}
      />

      {/* 1. Data Collection */}
      <DatasetUploadPanel />
      <DataPreviewTable previewData={previewData} title="Data Preview — Verify Rows & Column Types" />

      {/* 2. Data Cleaning & 3. Exploratory Data Analysis */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ModuleCard
          moduleId="data-science"
          icon={Sparkles}
          title="2. Data Cleaning — Fix Blanks & Duplicates"
          subtitle="Automatically fill missing values, remove duplicate rows, and save a clean copy."
        >
          <div className="p-5 space-y-4">
            <p className="text-[14px] text-slate-600 leading-[1.6]">
              Prepares a clean version of your dataset in <code className="bg-slate-100 px-1.5 py-0.5 rounded text-[13px]">processed/</code> so you can download it or feed it directly into Machine Learning.
            </p>
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={handleCleanDataset}
                disabled={!selectedDatasetId || loadingClean}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0D9488] hover:bg-teal-700 text-[13.5px] font-semibold text-white disabled:opacity-50"
              >
                {loadingClean ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4" />
                )}
                {loadingClean ? 'Cleaning...' : 'Clean Data & Save Copy'}
              </button>

              {selectedDatasetId && (
                <a
                  href={api.getDatasetDownloadUrl(selectedDatasetId)}
                  download
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-teal-200 bg-teal-50/70 hover:bg-teal-100/70 text-[13.5px] font-semibold text-[#0F766E]"
                >
                  <Download className="w-4 h-4" />
                  Download Active File
                </a>
              )}
            </div>

            {cleanReport && (
              <div className="p-3.5 rounded-lg bg-green-50 border border-green-200 text-[13.5px] text-green-800 flex flex-wrap items-center justify-between gap-2">
                <span>
                  Cleaned file saved! Rows: {cleanReport.report.rows_before} →{' '}
                  {cleanReport.report.rows_after}, duplicates removed:{' '}
                  {cleanReport.report.duplicates_removed}, blank cells:{' '}
                  {cleanReport.report.missing_handling?.missing_before} →{' '}
                  {cleanReport.report.missing_handling?.missing_after}.
                </span>
                <a
                  href={api.getDatasetDownloadUrl(cleanReport.cleaned_dataset_id)}
                  download
                  className="inline-flex items-center gap-1 font-semibold underline"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download Cleaned CSV
                </a>
              </div>
            )}
          </div>
        </ModuleCard>

        <ModuleCard
          moduleId="data-science"
          icon={BarChart3}
          title="3. Exploratory Data Analysis (EDA)"
          subtitle="Explore your spreadsheet to discover patterns, missing information, and important trends."
        >
          <div className="p-5 space-y-4">
            <p className="text-[14px] text-slate-600 leading-[1.6]">
              Calculates column averages, min/max ranges, missing-value rates, IQR outlier counts, correlations, and automatic visual distributions.
            </p>
            <button
              type="button"
              onClick={handleRunEda}
              disabled={!selectedDatasetId || loadingEda}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0D9488] hover:bg-teal-700 text-[13.5px] font-semibold text-white disabled:opacity-50"
            >
              {loadingEda ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {loadingEda ? 'Analyzing Data...' : 'Run Exploratory Analysis'}
            </button>
          </div>
        </ModuleCard>
      </div>

      {/* 4. Feature Engineering Card */}
      <ModuleCard
        moduleId="data-science"
        icon={Wrench}
        title="4. Feature Engineering — Prepare Columns for AI Models"
        subtitle="Scale numbers, encode categories into numbers, and extract calendar parts from dates."
      >
        <div className="p-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
            <div>
              <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">Number Scaling</label>
              <select
                value={scaling}
                onChange={(e) => setScaling(e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
              >
                <option value="standard">Standardize (mean 0, unit spread)</option>
                <option value="minmax">Min-Max (scale between 0 and 1)</option>
                <option value="none">Keep original scale</option>
              </select>
            </div>
            <div>
              <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">Category Encoding</label>
              <select
                value={encoding}
                onChange={(e) => setEncoding(e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
              >
                <option value="onehot">One-Hot Columns (recommended)</option>
                <option value="ordinal">Ordinal Integer Codes</option>
              </select>
            </div>
            <div className="flex items-end pb-2">
              <label className="inline-flex items-center gap-2 text-[13.5px] font-medium text-slate-800">
                <input
                  type="checkbox"
                  checked={extractDates}
                  onChange={(e) => setExtractDates(e.target.checked)}
                />
                Expand date columns (year, month, day)
              </label>
            </div>
          </div>

          <button
            type="button"
            onClick={handleEngineerFeatures}
            disabled={!selectedDatasetId || loadingEngineer}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-teal-200 bg-teal-50/70 hover:bg-teal-100/70 text-[13.5px] font-semibold text-[#0F766E] disabled:opacity-50"
          >
            {loadingEngineer ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <SlidersHorizontal className="w-4 h-4" />
            )}
            {loadingEngineer ? 'Transforming Features...' : 'Preview Engineered Features'}
          </button>

          {engineerResult && (
            <div className="p-4 rounded-xl bg-teal-50/60 border border-teal-200 space-y-2 text-[13.5px]">
              <div className="font-semibold text-[#0F766E]">
                Engineered {engineerResult.summary.engineered_feature_count} model-ready feature(s) from{' '}
                {engineerResult.summary.input_columns} input column(s).
              </div>
              <div className="flex flex-wrap gap-1.5">
                {engineerResult.engineered_feature_names.slice(0, 12).map((name) => (
                  <span
                    key={name}
                    className="px-2.5 py-0.5 rounded-full bg-white border border-teal-200 font-mono text-[12px] text-slate-800"
                  >
                    {name}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </ModuleCard>

      <AdvancedSection title="Advanced Cleaning & EDA Rules (Missing values, outliers & correlation style)">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5 text-[13.5px]">
          <div>
            <label className="block font-medium text-slate-800 mb-1.5">
              How to handle blank values
            </label>
            <select
              value={missingStrategy}
              onChange={(e) => setMissingStrategy(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
            >
              <option value="auto">Automatic (recommended)</option>
              <option value="median">Fill numbers with middle value (median)</option>
              <option value="mean">Fill numbers with average (mean)</option>
              <option value="mode">Fill with most common value</option>
              <option value="drop_rows">Remove rows with blank cells</option>
            </select>
          </div>
          <div>
            <label className="block font-medium text-slate-800 mb-1.5">
              Unusual extreme values (outliers)
            </label>
            <select
              value={outlierStrategy}
              onChange={(e) => setOutlierStrategy(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
            >
              <option value="">Keep all values</option>
              <option value="cap">Trim extreme highs and lows</option>
              <option value="remove">Remove rows with extreme values</option>
            </select>
          </div>
          <div>
            <label className="block font-medium text-slate-800 mb-1.5">
              Relationship calculation style
            </label>
            <select
              value={corrMethod}
              onChange={(e) => setCorrMethod(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
            >
              <option value="pearson">Standard linear (Pearson)</option>
              <option value="spearman">Rank order (Spearman)</option>
              <option value="kendall">Rank pairs (Kendall)</option>
            </select>
          </div>
        </div>
        <label className="inline-flex items-center gap-2 text-[13.5px] text-slate-800">
          <input
            type="checkbox"
            checked={dropDuplicates}
            onChange={(e) => setDropDuplicates(e.target.checked)}
          />
          Remove repeated (duplicate) rows during cleaning
        </label>
      </AdvancedSection>

      <ErrorBanner message={error} />

      {edaResult && (
        <PlainSummaryBox
          moduleId="data-science"
          title="EDA Discoveries in Plain English"
          subtitle="Next step: Clean any flagged issues above or open Machine Learning to train a predictor."
        >
          <p>
            <strong>File health:</strong> {edaResult.overview?.rows} rows and{' '}
            {edaResult.overview?.columns} columns checked.{' '}
            {missingReport?.total_missing > 0
              ? `Found ${missingReport.total_missing} blank cell(s) (${missingReport.overall_missing_percentage}%).`
              : 'No blank cells found.'}{' '}
            {edaResult.overview?.duplicate_rows > 0
              ? `Found ${edaResult.overview.duplicate_rows} repeated row(s).`
              : 'No repeated rows found.'}{' '}
            {outliersCount > 0
              ? `${outliersCount} column(s) contain unusual extreme values.`
              : 'All numeric ranges look consistent.'}
          </p>
          {edaResult.analytical_summary?.key_findings?.length > 0 && (
            <ul className="list-disc pl-5 space-y-1 pt-1">
              {edaResult.analytical_summary.key_findings.map((finding, idx) => (
                <li key={idx}>{finding}</li>
              ))}
            </ul>
          )}
        </PlainSummaryBox>
      )}

      {Object.keys(numericStats).length > 0 && (
        <ModuleCard
          moduleId="data-science"
          icon={BarChart3}
          title="Statistical Summary — Numeric Column Averages & Ranges"
          subtitle="Shows count, average, minimum, median, and maximum for every numeric column."
        >
          <div className="overflow-x-auto">
            <table className="min-w-full text-[13.5px] text-right">
              <thead className="bg-slate-50 text-slate-800 border-b border-slate-200 text-[12.5px]">
                <tr>
                  <th className="px-4 py-2.5 text-left font-semibold">Column</th>
                  <th className="px-4 py-2.5 font-semibold">Values</th>
                  <th className="px-4 py-2.5 font-semibold">Average</th>
                  <th className="px-4 py-2.5 font-semibold">Lowest</th>
                  <th className="px-4 py-2.5 font-semibold">Middle</th>
                  <th className="px-4 py-2.5 font-semibold">Highest</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {Object.entries(numericStats).map(([col, s]) => (
                  <tr key={col} className="hover:bg-teal-50/40">
                    <td className="px-4 py-2 text-left font-medium text-slate-900">{col}</td>
                    <td className="px-4 py-2 text-slate-700">{s.count}</td>
                    <td className="px-4 py-2 text-slate-700">{formatMetricValue(s.mean)}</td>
                    <td className="px-4 py-2 text-slate-700">{formatMetricValue(s.min)}</td>
                    <td className="px-4 py-2 text-slate-700">{formatMetricValue(s.median)}</td>
                    <td className="px-4 py-2 text-slate-700">{formatMetricValue(s.max)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ModuleCard>
      )}

      {/* 5. Data Visualization */}
      <EdaChartsView datasetId={selectedDatasetId} edaResult={edaResult} />
    </div>
  );
}
