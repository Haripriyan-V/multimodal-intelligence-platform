import React from 'react';
import {
  Activity,
  BarChart3,
  Bot,
  Brain,
  Cpu,
  Eye,
  LayoutDashboard,
  MessageSquareText,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { usePlatform } from '../hooks/usePlatform';

const NAV_ITEMS = [
  { id: 'overview', label: 'Platform Overview', icon: LayoutDashboard },
  { id: 'data-science', label: 'Data Science & EDA', icon: BarChart3 },
  { id: 'machine-learning', label: 'Machine Learning', icon: Brain },
  { id: 'decision-support', label: 'Decision Support', icon: ShieldCheck },
  { id: 'nlp', label: 'NLP Intelligence', icon: MessageSquareText },
  { id: 'vision', label: 'Computer Vision', icon: Eye },
  { id: 'genai', label: 'Generative AI', icon: Bot },
];

export default function DashboardLayout({ activeTab, onSelectTab, children }) {
  const { backendHealth, selectedDatasetId, selectedModelId, refreshHealth } = usePlatform();
  const isHealthy = backendHealth?.status === 'healthy';

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col lg:flex-row">
      <aside className="w-full lg:w-72 bg-slate-900 border-b lg:border-b-0 lg:border-r border-slate-800 flex flex-col shrink-0">
        <div className="p-5 border-b border-slate-800 flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-blue-600/20 border border-blue-500/40 flex items-center justify-center text-blue-400">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-white">
              Multimodal AI Platform
            </h1>
            <p className="text-xs text-slate-400">Intelligence & Decision Support</p>
          </div>
        </div>

        <nav className="p-3 flex-1 grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-1 gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectTab(item.id)}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors text-left ${
                  active
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 text-xs text-slate-400 space-y-2 hidden lg:block">
          <div className="flex items-center justify-between">
            <span>FastAPI Backend</span>
            <button
              type="button"
              onClick={refreshHealth}
              className="inline-flex items-center gap-1 text-slate-300 hover:text-white"
              title="Re-check API health"
            >
              <RefreshCw className="w-3 h-3" />
              Refresh
            </button>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={`h-2 w-2 rounded-full ${
                isHealthy ? 'bg-emerald-400' : 'bg-rose-400'
              }`}
            />
            <span className={isHealthy ? 'text-emerald-300' : 'text-rose-300'}>
              {isHealthy ? 'Connected (v1 API)' : 'Backend Unreachable'}
            </span>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-slate-800 bg-slate-900/60 backdrop-blur px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2 text-xs text-slate-300 truncate">
            <Activity className="w-4 h-4 text-blue-400 shrink-0" />
            <span className="text-slate-400">Active Dataset:</span>
            <span className="font-mono bg-slate-800 px-2 py-0.5 rounded text-slate-200 truncate">
              {selectedDatasetId || 'None'}
            </span>
            <span className="text-slate-600 hidden sm:inline">|</span>
            <span className="text-slate-400 hidden sm:inline">Active Model:</span>
            <span className="font-mono bg-slate-800 px-2 py-0.5 rounded text-slate-200 truncate hidden sm:inline">
              {selectedModelId || 'None'}
            </span>
          </div>
          <div className="flex items-center gap-2 lg:hidden">
            <span
              className={`h-2 w-2 rounded-full ${
                isHealthy ? 'bg-emerald-400' : 'bg-rose-400'
              }`}
            />
            <span className="text-xs text-slate-300">
              {isHealthy ? 'API Online' : 'Offline'}
            </span>
          </div>
        </header>

        <main className="flex-1 p-6 overflow-y-auto max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
