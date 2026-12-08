import React, { useEffect, useState } from 'react';
import { Bot, Sparkles } from 'lucide-react';
import { api } from '../services/api';

export default function GenAiPage() {
  const [capabilities, setCapabilities] = useState(null);
  const [templateName, setTemplateName] = useState('dataset_insight_summary');
  const [provider, setProvider] = useState('openai');
  const [datasetName, setDatasetName] = useState('customer_churn_sample.csv');
  const [goal, setGoal] = useState('Summarize churn drivers and data quality');
  const [edaContext, setEdaContext] = useState('30 rows, 8 columns, 0 missing values');
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getAiCapabilities()
      .then((res) => setCapabilities(res))
      .catch(() => {});
  }, []);

  const handleRender = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const vars =
        templateName === 'dataset_insight_summary'
          ? { dataset_name: datasetName, goal, eda_context: edaContext }
          : templateName === 'ml_model_explainer'
            ? {
                model_id: 'demo_model',
                task_type: 'classification',
                algorithm: 'random_forest',
                metrics: '{"accuracy": 0.9}',
                feature_importances: 'tenure_months, support_tickets',
              }
            : {
                context_goal: goal,
                risk_level: 'medium',
                recommendations: 'Review high-churn cohort',
                limitations: 'Small sample size',
              };
      const res = await api.previewGenAiPrompt({
        template_name: templateName,
        variables: vars,
        provider,
      });
      setPreview(res);
    } catch (err) {
      setError(err.message);
    }
  };

  const providers = capabilities?.generative_ai?.providers || [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Generative AI & Prompt Engineering</h2>
        <p className="text-xs text-slate-400 mt-1">
          Versioned prompt template rendering and LLM provider readiness checks (never fabricates LLM replies).
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {providers.map((p) => (
          <div key={p.provider} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white uppercase">{p.provider}</span>
              <span
                className={`text-xs px-2 py-0.5 rounded-full ${
                  p.configured
                    ? 'bg-emerald-950 text-emerald-300 border border-emerald-700'
                    : 'bg-amber-950 text-amber-300 border border-amber-700'
                }`}
              >
                {p.configured ? 'Configured' : `Requires ${p.required_env_var}`}
              </span>
            </div>
            <p className="text-xs text-slate-400 font-mono">Model: {p.model_name}</p>
          </div>
        ))}
      </div>

      <form onSubmit={handleRender} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Prompt Template</label>
            <select
              value={templateName}
              onChange={(e) => setTemplateName(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              <option value="dataset_insight_summary">dataset_insight_summary (v1.0.0)</option>
              <option value="ml_model_explainer">ml_model_explainer (v1.0.0)</option>
              <option value="decision_report_brief">decision_report_brief (v1.0.0)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Target Provider</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              <option value="openai">OpenAI</option>
              <option value="huggingface">Hugging Face</option>
            </select>
          </div>
        </div>

        {templateName === 'dataset_insight_summary' && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              value={datasetName}
              onChange={(e) => setDatasetName(e.target.value)}
              placeholder="Dataset Name"
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            />
            <input
              type="text"
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              placeholder="Goal"
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            />
            <input
              type="text"
              value={edaContext}
              onChange={(e) => setEdaContext(e.target.value)}
              placeholder="EDA Context"
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            />
          </div>
        )}

        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">{error}</div>
        )}

        <button
          type="submit"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
        >
          <Sparkles className="w-3.5 h-3.5" />
          Render Structured Prompt
        </button>
      </form>

      {preview && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Bot className="w-4 h-4 text-indigo-400" />
            Rendered Prompt ({preview.rendered_prompt.name} v{preview.rendered_prompt.version})
          </h3>
          <div className="text-xs text-slate-400">System Instruction:</div>
          <pre className="text-xs bg-slate-950 border border-slate-800 rounded p-3 text-slate-300 whitespace-pre-wrap">
            {preview.rendered_prompt.system_prompt}
          </pre>
          <div className="text-xs text-slate-400">User Prompt:</div>
          <pre className="text-xs bg-slate-950 border border-slate-800 rounded p-3 text-slate-300 whitespace-pre-wrap">
            {preview.rendered_prompt.user_prompt}
          </pre>
        </div>
      )}
    </div>
  );
}
