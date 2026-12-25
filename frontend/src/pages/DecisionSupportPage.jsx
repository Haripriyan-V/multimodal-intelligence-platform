import React, { useState } from 'react';
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  Loader2,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { downloadTextFile } from '../utils/formatters';
import {
  AdvancedSection,
  EmptyHint,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';
import MarkdownRenderer from '../components/MarkdownRenderer';

export default function DecisionSupportPage() {
  const {
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    models,
    selectedModelId,
    setSelectedModelId,
    latestPrediction,
    nlpResult,
    visionResult,
    decisionReport,
    setDecisionReport,
  } = usePlatform();

  const [contextGoal, setContextGoal] = useState('');
  const [priorities, setPriorities] = useState(['accuracy', 'risk', 'cost', 'time']);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);

  const togglePriority = (prio) => {
    setPriorities((prev) =>
      prev.includes(prio) ? (prev.length > 1 ? prev.filter((p) => p !== prio) : prev) : [...prev, prio]
    );
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const payload = {
        dataset_id: selectedDatasetId || null,
        model_id: selectedModelId || null,
        prediction_records:
          latestPrediction?.model_id === selectedModelId ? latestPrediction.input_records : null,
        context_goal: contextGoal.trim() || null,
        nlp_result: nlpResult || null,
        vision_result: visionResult || null,
        priorities,
      };
      const report = await api.generateDecisionReport(payload);
      setDecisionReport(report);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyMarkdown = () => {
    if (!decisionReport?.markdown_report) return;
    navigator.clipboard?.writeText(decisionReport.markdown_report).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  const handleDownloadReport = () => {
    if (!decisionReport?.markdown_report) return;
    downloadTextFile(
      'decision_support_report.md',
      decisionReport.markdown_report,
      'text/markdown;charset=utf-8'
    );
  };

  const riskBadge = (level) => {
    if (level === 'high') return 'bg-red-50 text-red-700 border-red-200';
    if (level === 'medium') return 'bg-amber-50 text-amber-800 border-amber-200';
    return 'bg-green-50 text-green-800 border-green-200';
  };

  const plainRiskText = (level) => {
    if (level === 'high') return 'High attention needed — notable data or model risks were flagged.';
    if (level === 'medium') return 'Moderate risk — review highlighted items before acting.';
    return 'Low risk — signals look steady across your supplied inputs.';
  };

  const histData = decisionReport?.historical_data_summary;
  const predData = decisionReport?.model_predictions_summary;

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="decision-support"
        icon={ShieldCheck}
        badge="Decision Intelligence Engine"
        title="Make Better Decisions (Decision Support)"
        description="Synthesize predictive analytics, risk analysis, recommendation rules, and business reporting—clearly separating historical facts from statistical estimates."
        example="Combine a customer dataset and trained model to generate prioritized recommendations, confidence scores, and a Markdown report."
        helpText="Select a spreadsheet, model, or recent NLP/Vision output below, then click Create Decision Report."
        guide={{
          what: 'A decision synthesis engine combining predictive analytics, risk scoring, and reporting.',
          why: 'Separates observed historical data from model forecasts and actionable suggestions.',
          input: 'Any combination of dataset, saved ML model, NLP output, or Vision output.',
          process: 'Detects BI/Financial signals, flags uncertainty risks, and ranks recommendations.',
          result: 'View risk badges, evidence cards, limitations, and download a Markdown report.',
        }}
      />

      <form onSubmit={handleGenerate}>
        <ModuleCard
          moduleId="decision-support"
          icon={ShieldCheck}
          title="Step 1: Choose Evidence Sources & Decision Goal"
          subtitle="Includes any recent NLP or Computer Vision findings automatically."
        >
          <div className="p-5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">Spreadsheet</label>
                <select
                  value={selectedDatasetId}
                  onChange={(e) => setSelectedDatasetId(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                >
                  <option value="">None</option>
                  {datasets.map((d) => (
                    <option key={d.dataset_id} value={d.dataset_id}>
                      {d.filename}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Saved Prediction Model (Optional)
                </label>
                <select
                  value={selectedModelId}
                  onChange={(e) => setSelectedModelId(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                >
                  <option value="">None</option>
                  {models.map((m) => (
                    <option key={m.model_id} value={m.model_id}>
                      {m.algorithm} ({m.target_column || 'groups'})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Decision Goal (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g., Reduce customer churn"
                  value={contextGoal}
                  onChange={(e) => setContextGoal(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="text-[13px] font-medium text-slate-800">
                Decision Priorities (Criteria Weighting)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {['accuracy', 'risk', 'cost', 'time', 'performance', 'sustainability'].map((p) => {
                  const active = priorities.includes(p);
                  return (
                    <button
                      key={p}
                      type="button"
                      onClick={() => togglePriority(p)}
                      className={`px-2.5 py-1 rounded-full text-[12.5px] font-medium border capitalize ${
                        active
                          ? 'bg-green-50 text-[#15803D] border-green-300'
                          : 'bg-white text-slate-600 border-slate-200'
                      }`}
                    >
                      {p}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="text-[12.5px] text-slate-600">
              Attached session signals:{' '}
              {nlpResult ? 'NLP Analysis ✓ ' : ''}
              {visionResult ? 'Vision Analysis ✓ ' : ''}
              {!nlpResult && !visionResult ? 'None attached yet (optional).' : ''}
            </div>

            <ErrorBanner message={error} />

            <button
              type="submit"
              disabled={
                loading || (!selectedDatasetId && !selectedModelId && !nlpResult && !visionResult)
              }
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#16A34A] hover:bg-green-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <ShieldCheck className="w-4 h-4" />
              )}
              {loading ? 'Synthesizing Report...' : 'Create Decision Report'}
            </button>
          </div>
        </ModuleCard>
      </form>

      {!decisionReport && (
        <EmptyHint
          title="No decision report yet"
          description="Select a dataset, prediction model, or recent NLP/Vision output above and click Create Decision Report."
        />
      )}

      {decisionReport && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[17px] sm:text-[18px] font-semibold text-slate-900">
              Decision Support Report
            </h2>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleCopyMarkdown}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13px] font-medium text-slate-800"
              >
                {copied ? <Check className="w-4 h-4 text-[#16A34A]" /> : <Copy className="w-4 h-4" />}
                {copied ? 'Copied' : 'Copy Markdown'}
              </button>
              <button
                type="button"
                onClick={handleDownloadReport}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#16A34A] hover:bg-green-700 text-[13px] font-semibold text-white shadow-sm"
              >
                <Download className="w-4 h-4" />
                Download Report (.md)
              </button>
            </div>
          </div>

          <PlainSummaryBox
            moduleId="decision-support"
            title="Executive Risk & Confidence Summary"
            subtitle="Disclaimer: Patterns reflect historical data and statistical models—not guaranteed future outcomes or personalized financial advice."
          >
            <div className="flex flex-wrap items-center gap-3 py-1">
              <span
                className={`inline-block px-3 py-0.5 rounded-full border text-xs font-bold uppercase ${riskBadge(
                  decisionReport.overall_risk_level
                )}`}
              >
                {decisionReport.overall_risk_level} Risk
              </span>
              <span className="text-slate-800 font-medium">
                {plainRiskText(decisionReport.overall_risk_level)}
              </span>
            </div>
            <p className="text-slate-600">
              {decisionReport.confidence_score !== null
                ? `Model confidence basis: ${Math.round(
                    Number(decisionReport.confidence_score) * 100
                  )}% (${decisionReport.confidence_basis}).`
                : `Confidence note: ${decisionReport.confidence_basis}`}
            </p>
          </PlainSummaryBox>

          {/* Clearly Separate Actual Historical Observations vs. Model Predictions */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <ModuleCard
              moduleId="decision-support"
              icon={FileText}
              title="1. Historical Data & Observed Signals (Facts)"
              subtitle="Measured directly from your uploaded dataset, text, or images."
            >
              <div className="p-5 text-xs space-y-2 text-slate-700">
                {histData?.dataset ? (
                  <div>
                    <strong>Dataset ({histData.dataset.name}):</strong> {histData.dataset.rows} rows,{' '}
                    {histData.dataset.columns} columns, {histData.dataset.overall_missing_percentage}% missing cells,{' '}
                    {histData.dataset.duplicate_rows} duplicate row(s).
                  </div>
                ) : (
                  <div className="text-slate-500">No historical dataset attached.</div>
                )}
                {histData?.nlp_observations && (
                  <div>
                    <strong>Text Signal:</strong> {histData.nlp_observations.sentiment} sentiment (
                    {Math.round((histData.nlp_observations.sentiment_confidence || 0) * 100)}% confidence).
                  </div>
                )}
                {histData?.domain_signals?.map((sig, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg bg-green-50/60 border border-green-200">
                    <strong>{sig.title}:</strong> {sig.detail}
                  </div>
                ))}
              </div>
            </ModuleCard>

            <ModuleCard
              moduleId="decision-support"
              icon={TrendingUp}
              title="2. Predictive Analytics & Estimates (Not Guaranteed)"
              subtitle="Outputs produced by trained machine learning models."
            >
              <div className="p-5 text-xs space-y-2 text-slate-700">
                {predData?.model ? (
                  <div>
                    <strong>Model ({predData.model.algorithm}):</strong> {predData.model.task_type} predicting{' '}
                    <span className="font-mono">{predData.model.target_column || 'clusters'}</span>.
                  </div>
                ) : (
                  <div className="text-slate-500">No ML model attached.</div>
                )}
                {predData?.predictions?.items?.length > 0 && (
                  <div className="p-2.5 rounded-lg bg-purple-50/60 border border-purple-200">
                    <strong>Sample Estimates ({predData.predictions.count}):</strong>{' '}
                    {predData.predictions.items
                      .slice(0, 3)
                      .map((p) => `#${p.row_index}: ${p.prediction}`)
                      .join(', ')}
                  </div>
                )}
              </div>
            </ModuleCard>
          </div>

          <ModuleCard
            moduleId="decision-support"
            icon={CheckCircle2}
            title="3. Recommendation Engine (Suggested Next Steps)"
            subtitle="Evidence-backed actions ranked by priority."
          >
            <div className="divide-y divide-slate-100">
              {decisionReport.recommendations.map((rec) => (
                <div key={rec.id} className="p-5 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[15px] font-semibold text-slate-900">{rec.title}</span>
                    <span className="text-[12px] font-medium uppercase px-2.5 py-0.5 rounded-full bg-green-50 border border-green-200 text-[#15803D]">
                      {rec.priority} priority • {rec.category}
                    </span>
                  </div>
                  <p className="text-[14px] text-slate-700 leading-[1.6]">{rec.action}</p>
                  {rec.reasoning && (
                    <p className="text-[13px] text-slate-600">
                      <strong className="text-slate-800 font-medium">Reasoning: </strong>
                      {rec.reasoning}
                    </p>
                  )}
                  {rec.expected_outcome && (
                    <p className="text-[12.5px] text-slate-500">
                      <strong className="text-slate-700 font-medium">Expected Outcome: </strong>
                      {rec.expected_outcome}
                    </p>
                  )}
                  {rec.evidence && Object.keys(rec.evidence).length > 0 && (
                    <AdvancedSection title="Supporting evidence numbers">
                      <pre className="text-[12px] bg-[#F4F6FA] border border-slate-200 rounded-lg p-3 text-slate-600 overflow-x-auto">
                        {JSON.stringify(rec.evidence, null, 2)}
                      </pre>
                    </AdvancedSection>
                  )}
                </div>
              ))}
            </div>
          </ModuleCard>

          {decisionReport.alternatives_comparison?.alternatives?.length > 0 && (
            <ModuleCard
              moduleId="decision-support"
              icon={TrendingUp}
              title="Alternatives Comparison & Criteria Trade-Offs"
              subtitle={`Ranked by priorities: ${(decisionReport.priorities || []).join(', ')}`}
            >
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-[13.5px]">
                  <thead className="bg-slate-50 border-b border-slate-200 text-[12.5px] text-slate-700">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Alternative</th>
                      <th className="px-4 py-2.5 font-semibold">Weighted Score</th>
                      <th className="px-4 py-2.5 font-semibold">Trade-Offs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {decisionReport.alternatives_comparison.alternatives.map((alt, i) => (
                      <tr key={i} className={i === 0 ? 'bg-green-50/40' : ''}>
                        <td className="px-4 py-3 font-medium text-slate-900">
                          {alt.name}
                          <div className="text-[12.5px] font-normal text-slate-600 mt-0.5">
                            {alt.description}
                          </div>
                        </td>
                        <td className="px-4 py-3 font-mono font-semibold text-[#15803D]">
                          {Math.round(alt.weighted_score * 100)}%
                        </td>
                        <td className="px-4 py-3 text-[12.5px] text-slate-600">
                          <div>+ {alt.pros?.[0]}</div>
                          <div>− {alt.cons?.[0]}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </ModuleCard>
          )}

          <ModuleCard
            moduleId="decision-support"
            icon={AlertTriangle}
            title="4. Risk Analysis & Explicit Limitations"
          >
            <div className="p-5 space-y-3">
              {decisionReport.risk_flags?.length > 0 && (
                <div className="space-y-2">
                  {decisionReport.risk_flags.map((flag, i) => (
                    <div
                      key={i}
                      className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-900"
                    >
                      <strong className="uppercase">{flag.severity}</strong> ({flag.category}):{' '}
                      {flag.detail}
                    </div>
                  ))}
                </div>
              )}
              <ul className="list-disc pl-5 space-y-1 text-xs text-slate-600">
                {decisionReport.limitations.map((lim, idx) => (
                  <li key={idx}>{lim}</li>
                ))}
              </ul>
            </div>
          </ModuleCard>

          <AdvancedSection title="Business Report Preview">
            <div className="p-4 bg-white border border-slate-200 rounded-lg">
              <MarkdownRenderer content={decisionReport.markdown_report} />
            </div>
          </AdvancedSection>
        </div>
      )}
    </div>
  );
}
