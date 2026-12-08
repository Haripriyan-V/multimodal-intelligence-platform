import React, { useState } from 'react';
import { AlertTriangle, CheckCircle2, FileText, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { formatMetricValue } from '../utils/formatters';

export default function DecisionSupportPage() {
  const {
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    models,
    selectedModelId,
    setSelectedModelId,
    latestPrediction,
    decisionReport,
    setDecisionReport,
  } = usePlatform();

  const [contextGoal, setContextGoal] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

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
      };
      const report = await api.generateDecisionReport(payload);
      setDecisionReport(report);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const riskBadge = (level) => {
    if (level === 'high') return 'bg-rose-950 text-rose-300 border-rose-700';
    if (level === 'medium') return 'bg-amber-950 text-amber-300 border-amber-700';
    return 'bg-emerald-950 text-emerald-300 border-emerald-700';
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Intelligent Decision Support</h2>
        <p className="text-xs text-slate-400 mt-1">
          Synthesize EDA findings, model evaluation metrics, and predictions into evidence-backed
          recommendations with explicit confidence and limitations.
        </p>
      </div>

      <form
        onSubmit={handleGenerate}
        className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Dataset Context</label>
            <select
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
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
            <label className="block text-xs text-slate-400 mb-1">Trained Model</label>
            <select
              value={selectedModelId}
              onChange={(e) => setSelectedModelId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              <option value="">None</option>
              {models.map((m) => (
                <option key={m.model_id} value={m.model_id}>
                  {m.model_id} ({m.algorithm})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Decision Objective (Optional)</label>
            <input
              type="text"
              placeholder="e.g., Prioritize retention outreach"
              value={contextGoal}
              onChange={(e) => setContextGoal(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            />
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading || (!selectedDatasetId && !selectedModelId)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white disabled:opacity-50"
        >
          <ShieldCheck className="w-4 h-4" />
          {loading ? 'Synthesizing Report...' : 'Generate Decision Support Report'}
        </button>
      </form>

      {decisionReport && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <div className="text-xs text-slate-400">Overall Risk Level</div>
              <div className="mt-2">
                <span
                  className={`inline-block px-3 py-1 rounded-full border text-xs font-semibold uppercase ${riskBadge(
                    decisionReport.overall_risk_level
                  )}`}
                >
                  {decisionReport.overall_risk_level}
                </span>
              </div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 md:col-span-2">
              <div className="text-xs text-slate-400">Model Confidence & Basis</div>
              <div className="text-lg font-bold text-white mt-1 font-mono">
                {decisionReport.confidence_score !== null
                  ? formatMetricValue(decisionReport.confidence_score)
                  : 'N/A (Dataset-only analysis)'}
              </div>
              <p className="text-xs text-slate-300 mt-1">{decisionReport.confidence_basis}</p>
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Prioritized Recommendations
            </h3>
            <div className="space-y-3">
              {decisionReport.recommendations.map((rec) => (
                <div
                  key={rec.id}
                  className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-white">{rec.title}</span>
                    <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      {rec.priority} priority • {rec.category}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{rec.action}</p>
                  {rec.evidence && Object.keys(rec.evidence).length > 0 && (
                    <pre className="text-[11px] bg-slate-900 border border-slate-800 rounded p-2.5 text-slate-400 overflow-x-auto">
                      {JSON.stringify(rec.evidence, null, 2)}
                    </pre>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              Risk Flags & Explicit Limitations
            </h3>
            {decisionReport.risk_flags?.length > 0 && (
              <div className="space-y-2">
                {decisionReport.risk_flags.map((flag, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-lg bg-amber-950/30 border border-amber-800/50 text-xs text-amber-200"
                  >
                    <strong className="uppercase">{flag.severity}</strong> ({flag.category}):{' '}
                    {flag.detail}
                  </div>
                ))}
              </div>
            )}
            <ul className="list-disc pl-5 space-y-1 text-xs text-slate-300">
              {decisionReport.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <FileText className="w-4 h-4 text-sky-400" />
              Exportable Markdown Report
            </h3>
            <pre className="text-xs bg-slate-950 border border-slate-800 rounded-lg p-4 text-slate-300 whitespace-pre-wrap">
              {decisionReport.markdown_report}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
