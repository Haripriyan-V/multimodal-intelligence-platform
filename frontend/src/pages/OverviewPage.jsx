import React from 'react';
import { ArrowRight, BarChart3, Brain, Database, ShieldCheck } from 'lucide-react';
import { usePlatform } from '../hooks/usePlatform';

export default function OverviewPage({ onNavigate }) {
  const { datasets, models, edaResult, decisionReport, backendHealth } = usePlatform();

  const cards = [
    {
      label: 'Available Datasets',
      value: datasets.length,
      sub: 'CSV & Excel workspace files',
      icon: Database,
      color: 'text-blue-400',
    },
    {
      label: 'Trained ML Models',
      value: models.length,
      sub: 'Serialized Scikit-learn pipelines',
      icon: Brain,
      color: 'text-purple-400',
    },
    {
      label: 'EDA Status',
      value: edaResult ? `${edaResult.overview?.rows || 0} rows` : 'Not Run',
      sub: edaResult ? `${edaResult.overview?.columns || 0} features profiled` : 'Run EDA in Data Science',
      icon: BarChart3,
      color: 'text-emerald-400',
    },
    {
      label: 'Decision Risk Level',
      value: decisionReport ? decisionReport.overall_risk_level.toUpperCase() : 'Pending',
      sub: decisionReport
        ? `${decisionReport.recommendations?.length || 0} recommendations`
        : 'Generate report from insights',
      icon: ShieldCheck,
      color: 'text-amber-400',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="bg-gradient-to-br from-slate-900 via-slate-900 to-blue-950/40 border border-slate-800 rounded-2xl p-6 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/30 text-blue-300 text-xs font-medium">
          Multimodal Intelligence & Decision Support Platform • v0.5
        </div>
        <h2 className="text-2xl font-bold text-white tracking-tight">
          Unified AI Analytics, Modeling & Explainable Decision Support
        </h2>
        <p className="text-sm text-slate-300 max-w-3xl leading-relaxed">
          Ingest structured datasets, run automated cleaning and exploratory data analysis, train
          leakage-free classification, regression, or clustering models, and synthesize evidence-backed
          recommendations with explicit confidence and limitations.
        </p>
        <div className="pt-2 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => onNavigate('data-science')}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium text-white"
          >
            Start with Data Science
            <ArrowRight className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => onNavigate('machine-learning')}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm font-medium text-slate-200"
          >
            Train ML Models
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">{card.label}</span>
                <Icon className={`w-4 h-4 ${card.color}`} />
              </div>
              <div className="text-2xl font-bold text-white">{card.value}</div>
              <p className="text-xs text-slate-400">{card.sub}</p>
            </div>
          );
        })}
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white">Platform Workflow & Architecture</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-300">
          <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1.5">
            <div className="font-semibold text-blue-300">1. Data Science Pipeline</div>
            <p className="text-slate-400">
              Upload CSV/Excel files, inspect missingness & duplicates, run cleaning transformations,
              and profile distributions & correlations.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1.5">
            <div className="font-semibold text-purple-300">2. Machine Learning Engine</div>
            <p className="text-slate-400">
              Split train/test sets cleanly, train Scikit-learn pipelines without data leakage, inspect
              metrics, and run real-time inference.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1.5">
            <div className="font-semibold text-emerald-300">3. Decision Support Synthesis</div>
            <p className="text-slate-400">
              Combine EDA signals and ML metrics into prioritized recommendations with supporting
              evidence, risk flags, and explicit limitations.
            </p>
          </div>
        </div>
        <p className="text-xs text-slate-500">
          Backend Health: {backendHealth?.status === 'healthy' ? 'Connected to FastAPI' : 'Disconnected'}
        </p>
      </div>
    </div>
  );
}
