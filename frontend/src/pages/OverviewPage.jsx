import React from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  Bot,
  Brain,
  CheckCircle2,
  Database,
  Eye,
  Layers,
  MessageSquareText,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import { usePlatform } from '../hooks/usePlatform';
import { describeMetricPlainly, formatBytes, formatMetricValue } from '../utils/formatters';
import { getModuleTheme } from '../utils/theme';

export default function OverviewPage({ onNavigate }) {
  const {
    datasets,
    selectedDatasetId,
    previewData,
    models,
    selectedModelId,
    edaResult,
    decisionReport,
    backendHealth,
  } = usePlatform();

  const activeModel = models.find((m) => m.model_id === selectedModelId) || models[0] || null;
  const activeDatasetMeta = datasets.find((d) => d.dataset_id === selectedDatasetId) || null;
  const isHealthy = backendHealth?.status === 'healthy';

  const featureCards = [
    {
      id: 'data-science',
      title: 'Understand Your Data',
      tag: 'Data Science',
      description:
        'Upload a CSV or Excel spreadsheet to clean blank cells, explore averages, spot outliers, and build charts.',
      actionLabel: 'Open Data Science',
      icon: BarChart3,
    },
    {
      id: 'machine-learning',
      title: 'Make Predictions',
      tag: 'Machine Learning',
      description:
        'Automatically place new records into categories, forecast numbers, or group similar rows from your data.',
      actionLabel: 'Open Machine Learning',
      icon: Brain,
    },
    {
      id: 'nlp',
      title: 'Understand Text',
      tag: 'Natural Language Processing',
      description:
        'Check sentiment, extract names and dates, summarize long documents, and answer questions from written text.',
      actionLabel: 'Open Text Tools',
      icon: MessageSquareText,
    },
    {
      id: 'vision',
      title: 'Understand Images',
      tag: 'Computer Vision',
      description:
        'Upload photos or short video clips to classify scenes, detect and box objects, and highlight visual regions.',
      actionLabel: 'Open Computer Vision',
      icon: Eye,
    },
    {
      id: 'genai',
      title: 'Ask AI Questions',
      tag: 'Generative AI & RAG',
      description:
        'Chat with AI grounded in your datasets, models, and uploaded documents with clear source citations.',
      actionLabel: 'Open AI Assistant',
      icon: Bot,
    },
    {
      id: 'decision-support',
      title: 'Make Better Decisions',
      tag: 'Decision Support',
      description:
        'Combine insights, predictions, and risk checks into prioritized recommendations and downloadable reports.',
      actionLabel: 'Open Decision Support',
      icon: ShieldCheck,
    },
  ];

  const recentActivities = [];
  if (decisionReport) {
    recentActivities.push({
      area: 'Decision Support',
      detail: `Created decision report (${decisionReport.overall_risk_level} risk, ${
        decisionReport.recommendations?.length || 0
      } suggestions)`,
      targetTab: 'decision-support',
    });
  }
  if (edaResult) {
    recentActivities.push({
      area: 'Data Science',
      detail: `Explored ${edaResult.overview?.rows || 0} rows across ${
        edaResult.overview?.columns || 0
      } columns`,
      targetTab: 'data-science',
    });
  }
  models.slice(0, 2).forEach((m) => {
    recentActivities.push({
      area: 'Prediction Model',
      detail: `${m.algorithm} (${m.task_type}) ready for predictions`,
      targetTab: 'machine-learning',
    });
  });
  datasets.slice(0, 2).forEach((d) => {
    recentActivities.push({
      area: 'Dataset',
      detail: `${d.filename} (${formatBytes(d.size_bytes)}) ready`,
      targetTab: 'data-science',
    });
  });

  const activeMetricSummary = activeModel?.metrics
    ? Object.entries(activeModel.metrics)
        .map(([k, v]) => ({ key: k, val: v, plain: describeMetricPlainly(k, v) }))
        .find((m) => m.plain)
    : null;

  return (
    <div className="space-y-6">
      {/* Hero Section */}
      <section className="bg-white border border-slate-200 border-t-4 border-t-[#2563EB] rounded-xl shadow-sm p-6 sm:p-7 space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
          <div className="space-y-2.5 max-w-3xl">
            <span className="inline-flex items-center gap-1.5 text-[12px] font-medium px-2.5 py-1 rounded-full bg-blue-50 text-[#2563EB] border border-blue-200">
              <Layers className="w-3.5 h-3.5" />
              Integrated AI Multimodal Workspace
            </span>
            <h1 className="text-[22px] sm:text-[24px] font-semibold text-slate-900 tracking-tight leading-[1.3]">
              Understand Your Data. Discover Insights. Make Better Decisions.
            </h1>
            <p className="text-[14px] text-slate-600 leading-[1.6]">
              Analyze spreadsheets, documents, images, and short videos in one beginner-friendly AI
              platform. Explore trends, train real prediction models, ask grounded AI questions, and
              generate actionable decision reports.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <button
              type="button"
              onClick={() => onNavigate('data-science')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-[13.5px] font-semibold shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
            >
              <Upload className="w-4 h-4" />
              Upload Dataset
            </button>
            <button
              type="button"
              onClick={() => onNavigate('multimodal')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-blue-50/70 border border-blue-200 hover:bg-blue-100/70 text-[#2563EB] text-[13.5px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
            >
              <Layers className="w-4 h-4" />
              Explore All Tools
            </button>
          </div>
        </div>

        {/* Live Workspace Metrics Strip */}
        <div className="pt-5 border-t border-slate-100 grid grid-cols-2 lg:grid-cols-4 gap-3.5">
          <div className="rounded-xl bg-teal-50/70 border border-teal-200 p-3.5 flex items-center gap-3">
            <span className="h-9 w-9 rounded-lg bg-teal-100 text-[#0D9488] flex items-center justify-center shrink-0">
              <Database className="w-4 h-4" />
            </span>
            <div className="min-w-0">
              <div className="text-[12px] font-medium text-slate-600">Active Dataset</div>
              <div className="text-[15px] font-semibold text-slate-900 truncate">
                {activeDatasetMeta?.filename || `${datasets.length} available`}
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-purple-50/70 border border-purple-200 p-3.5 flex items-center gap-3">
            <span className="h-9 w-9 rounded-lg bg-purple-100 text-[#7C3AED] flex items-center justify-center shrink-0">
              <Brain className="w-4 h-4" />
            </span>
            <div>
              <div className="text-[12px] font-medium text-slate-600">Trained Models</div>
              <div className="text-[15px] font-semibold text-slate-900">{models.length} saved</div>
            </div>
          </div>

          <div className="rounded-xl bg-blue-50/70 border border-blue-200 p-3.5 flex items-center gap-3">
            <span className="h-9 w-9 rounded-lg bg-blue-100 text-[#2563EB] flex items-center justify-center shrink-0">
              <Activity className="w-4 h-4" />
            </span>
            <div>
              <div className="text-[12px] font-medium text-slate-600">Current Analysis</div>
              <div className="text-[15px] font-semibold text-slate-900">
                {edaResult ? `${edaResult.overview?.rows || 0} rows explored` : 'Ready to start'}
              </div>
            </div>
          </div>

          <div
            className={`rounded-xl border p-3.5 flex items-center gap-3 ${
              isHealthy ? 'bg-green-50/70 border-green-200' : 'bg-red-50/70 border-red-200'
            }`}
          >
            <span
              className={`h-9 w-9 rounded-lg flex items-center justify-center shrink-0 ${
                isHealthy ? 'bg-green-100 text-[#16A34A]' : 'bg-red-100 text-red-600'
              }`}
            >
              <CheckCircle2 className="w-4 h-4" />
            </span>
            <div>
              <div className="text-[12px] font-medium text-slate-600">System Connection</div>
              <div className="text-[15px] font-semibold text-slate-900">
                {isHealthy ? 'Connected & Ready' : 'Backend Offline'}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Featured AI Products Grid */}
      <section className="space-y-3.5">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-[18px] font-semibold text-slate-900">Featured AI Modules</h2>
            <p className="text-[13px] text-slate-600">
              Choose an AI product below to explore your data, train models, inspect images, or ask questions.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('multimodal')}
            className="text-[13px] font-semibold text-[#2563EB] hover:underline inline-flex items-center gap-1"
          >
            Run all modules together in Multimodal Hub
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {featureCards.map((card) => {
            const Icon = card.icon;
            const theme = getModuleTheme(card.id);
            return (
              <div
                key={card.id}
                className={`bg-white border ${theme.border} ${theme.topBar} rounded-xl shadow-sm p-5 flex flex-col justify-between gap-4 hover:shadow-md transition-all`}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`h-11 w-11 rounded-xl ${theme.iconBg} border ${theme.border} flex items-center justify-center shrink-0`}
                    >
                      <Icon className="w-5 h-5" />
                    </span>
                    <span
                      className={`text-[12px] font-medium px-2.5 py-0.5 rounded-full border ${theme.badge}`}
                    >
                      {card.tag}
                    </span>
                  </div>
                  <div className="space-y-1.5">
                    <h3 className="text-[16px] font-semibold text-slate-900">{card.title}</h3>
                    <p className="text-[13.5px] text-slate-600 leading-[1.55]">{card.description}</p>
                  </div>
                </div>
                <div className="pt-2 border-t border-slate-100">
                  <button
                    type="button"
                    onClick={() => onNavigate(card.id)}
                    className={`w-full inline-flex items-center justify-center gap-1.5 px-3.5 py-2.5 rounded-lg text-[13.5px] font-semibold transition-colors ${theme.button}`}
                  >
                    {card.actionLabel}
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="bg-slate-50 px-5 py-3.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[16px] font-semibold text-slate-900">How It Works in 4 Simple Steps</h2>
          <button
            type="button"
            onClick={() => onNavigate('multimodal')}
            className="text-[13px] font-semibold text-[#2563EB] hover:underline"
          >
            Try Combined Workflow →
          </button>
        </div>
        <div className="p-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              {
                step: 'Step 1',
                title: 'Upload Your Information',
                desc: 'Add a spreadsheet (CSV or Excel), paste feedback or documents, or pick an image or video.',
                accent: 'bg-teal-50/70 border-teal-200 text-[#0D9488]',
              },
              {
                step: 'Step 2',
                title: 'Pick an AI Tool',
                desc: 'Spot patterns, train a prediction model, analyze text, detect objects, or ask AI.',
                accent: 'bg-purple-50/70 border-purple-200 text-[#7C3AED]',
              },
              {
                step: 'Step 3',
                title: 'Run Real Analysis',
                desc: 'FastAPI executes Python Data Science, Scikit-learn, spaCy/Transformers, and PyTorch models.',
                accent: 'bg-orange-50/70 border-orange-200 text-[#EA580C]',
              },
              {
                step: 'Step 4',
                title: 'Review & Export Results',
                desc: 'Inspect plain-English findings, charts, risk flags, and download cleaned CSV or Markdown reports.',
                accent: 'bg-green-50/70 border-green-200 text-[#16A34A]',
              },
            ].map((s) => (
              <div key={s.step} className={`border rounded-xl p-4 space-y-1.5 ${s.accent.split(' ').slice(0, 2).join(' ')}`}>
                <div className={`text-[12.5px] font-semibold ${s.accent.split(' ')[2]}`}>{s.step}</div>
                <div className="text-[14.5px] font-semibold text-slate-900">{s.title}</div>
                <p className="text-[13px] text-slate-600 leading-[1.55]">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Active Workspace Status + Recent Activity */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <h2 className="text-[15px] font-semibold text-slate-900 flex items-center gap-2">
              <Database className="w-4 h-4 text-[#0D9488]" />
              Current Dataset
            </h2>
            <button
              type="button"
              onClick={() => onNavigate('data-science')}
              className="text-[13px] font-medium text-[#0D9488] hover:underline"
            >
              Change file
            </button>
          </div>
          {selectedDatasetId ? (
            <div className="space-y-1.5 text-[13.5px]">
              <div className="font-semibold text-slate-900 truncate">
                {activeDatasetMeta?.filename || selectedDatasetId}
              </div>
              <div className="text-slate-600">
                {previewData
                  ? `${previewData.rows} rows and ${previewData.columns} columns`
                  : 'Loaded and ready'}
              </div>
              {previewData?.duplicate_rows > 0 && (
                <div className="text-[12.5px] text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5">
                  Contains {previewData.duplicate_rows} duplicate row(s) you can clean up.
                </div>
              )}
            </div>
          ) : (
            <p className="text-[13.5px] text-slate-500">
              No spreadsheet selected yet. Open Data Science to upload yours or pick a sample file.
            </p>
          )}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <h2 className="text-[15px] font-semibold text-slate-900 flex items-center gap-2">
              <Brain className="w-4 h-4 text-[#7C3AED]" />
              Current Prediction Model
            </h2>
            <button
              type="button"
              onClick={() => onNavigate('machine-learning')}
              className="text-[13px] font-medium text-[#7C3AED] hover:underline"
            >
              Open ML
            </button>
          </div>
          {activeModel ? (
            <div className="space-y-1.5 text-[13.5px]">
              <div className="font-semibold text-slate-900">
                Predicts <span className="font-mono text-[#7C3AED]">{activeModel.target_column || 'groups'}</span>
              </div>
              <div className="text-slate-600">
                {activeMetricSummary
                  ? activeMetricSummary.plain
                  : `Trained and evaluated (${formatMetricValue(
                      Object.values(activeModel.metrics || {})[0]
                    )}).`}
              </div>
            </div>
          ) : (
            <p className="text-[13.5px] text-slate-500">
              No prediction model saved yet. Visit Machine Learning to train one on your dataset.
            </p>
          )}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <h2 className="text-[15px] font-semibold text-slate-900">Recent Activity</h2>
          </div>
          {recentActivities.length > 0 ? (
            <ul className="space-y-2 text-[13px]">
              {recentActivities.slice(0, 4).map((act, idx) => (
                <li key={idx} className="flex items-center justify-between gap-2">
                  <span className="text-slate-600 truncate">
                    <strong className="text-slate-900 font-medium">{act.area}: </strong>
                    {act.detail}
                  </span>
                  <button
                    type="button"
                    onClick={() => onNavigate(act.targetTab)}
                    className="text-[#2563EB] hover:underline shrink-0 font-medium"
                  >
                    Open
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-[13.5px] text-slate-500">
              No activity yet. Choose any module card above to get started.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
