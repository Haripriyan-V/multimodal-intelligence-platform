import React, { useMemo, useState } from 'react';
import {
  BarChart3,
  Bot,
  Brain,
  CheckCircle2,
  Database,
  Eye,
  Home,
  Layers,
  Menu,
  MessageSquareText,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react';
import { usePlatform } from '../hooks/usePlatform';
import { api } from '../services/api';
import { getModuleTheme } from '../utils/theme';

const NAV_ITEMS = [
  { id: 'overview', label: 'Home', icon: Home },
  { id: 'multimodal', label: 'Multimodal Hub', icon: Layers },
  { id: 'data-science', label: 'Data Science', icon: BarChart3 },
  { id: 'machine-learning', label: 'Machine Learning', icon: Brain },
  { id: 'nlp', label: 'NLP', icon: MessageSquareText },
  { id: 'vision', label: 'Computer Vision', icon: Eye },
  { id: 'genai', label: 'Generative AI', icon: Bot },
  { id: 'decision-support', label: 'Decision Support', icon: ShieldCheck },
];

export default function DashboardLayout({ activeTab, onSelectTab, children }) {
  const {
    backendHealth,
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    models,
    selectedModelId,
    setSelectedModelId,
    refreshHealth,
  } = usePlatform();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchFocused, setSearchFocused] = useState(false);

  const isHealthy = backendHealth?.status === 'healthy';
  const isChecking = backendHealth?.status === 'checking';
  const statusText = isChecking ? 'Checking...' : isHealthy ? 'Connected' : 'Offline';

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return [];
    const results = [];

    NAV_ITEMS.forEach((item) => {
      if (item.label.toLowerCase().includes(q)) {
        results.push({
          type: 'Module',
          label: item.label,
          sub: 'Open workspace',
          onSelect: () => {
            onSelectTab(item.id);
            setSearchQuery('');
            setMobileMenuOpen(false);
          },
        });
      }
    });

    datasets.forEach((ds) => {
      if (ds.filename.toLowerCase().includes(q) || ds.dataset_id.toLowerCase().includes(q)) {
        results.push({
          type: 'Dataset',
          label: ds.filename,
          sub: `${ds.category} file`,
          onSelect: () => {
            setSelectedDatasetId(ds.dataset_id);
            onSelectTab('data-science');
            setSearchQuery('');
            setMobileMenuOpen(false);
          },
        });
      }
    });

    models.forEach((m) => {
      if (
        m.model_id.toLowerCase().includes(q) ||
        (m.algorithm || '').toLowerCase().includes(q) ||
        (m.task_type || '').toLowerCase().includes(q)
      ) {
        results.push({
          type: 'Model',
          label: m.model_id,
          sub: `${m.task_type} • ${m.algorithm}`,
          onSelect: () => {
            setSelectedModelId(m.model_id);
            onSelectTab('machine-learning');
            setSearchQuery('');
            setMobileMenuOpen(false);
          },
        });
      }
    });

    return results.slice(0, 8);
  }, [searchQuery, datasets, models, onSelectTab, setSelectedDatasetId, setSelectedModelId]);

  const handleNavClick = (id) => {
    onSelectTab(id);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F4F6FA] text-slate-900">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
        {/* Top Utility Row */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button
            type="button"
            onClick={() => handleNavClick('overview')}
            className="flex items-center gap-3 text-left group shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] rounded-lg"
          >
            <span className="h-9 w-9 rounded-lg bg-[#2563EB] text-white flex items-center justify-center shrink-0 shadow-sm">
              <Layers className="w-4 h-4" />
            </span>
            <div>
              <span className="font-semibold text-[18px] sm:text-[20px] text-slate-900 tracking-tight group-hover:text-[#2563EB] transition-colors block leading-tight">
                Multimodal Intelligence
              </span>
              <span className="text-[12px] text-slate-500 hidden sm:block leading-tight">
                AI Analytics &amp; Decision Support Platform
              </span>
            </div>
          </button>

          <div className="flex items-center gap-2.5 flex-1 justify-end min-w-0">
            <div className="relative hidden sm:block w-full max-w-xs lg:max-w-sm">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => setSearchFocused(true)}
                onBlur={() => setTimeout(() => setSearchFocused(false), 150)}
                placeholder="Search modules, datasets, or models..."
                aria-label="Search modules, datasets, or models"
                className="w-full pl-9 pr-3 py-2 text-[14px] bg-[#F4F6FA] border border-slate-200 rounded-lg text-slate-900 placeholder-slate-500 focus:bg-white focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/20"
              />
              {searchFocused && searchQuery.trim() && (
                <div className="absolute right-0 mt-1.5 w-full min-w-[280px] bg-white border border-slate-200 rounded-xl shadow-lg py-1 z-40">
                  {searchResults.length > 0 ? (
                    searchResults.map((res, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onMouseDown={() => res.onSelect()}
                        className="w-full px-3.5 py-2 text-left hover:bg-slate-50 flex items-center justify-between gap-2"
                      >
                        <div className="min-w-0">
                          <div className="text-[13.5px] font-medium text-slate-900 truncate">
                            {res.label}
                          </div>
                          <div className="text-[12px] text-slate-500 truncate">{res.sub}</div>
                        </div>
                        <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[#F4F6FA] border border-slate-200 text-slate-600 shrink-0">
                          {res.type}
                        </span>
                      </button>
                    ))
                  ) : (
                    <div className="px-3.5 py-2.5 text-[13px] text-slate-500">
                      No matching items found.
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="relative shrink-0">
              <button
                type="button"
                onClick={() => setSettingsOpen((prev) => !prev)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13.5px] font-medium text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
                aria-label="Workspace settings and system status"
                aria-expanded={settingsOpen}
              >
                <span
                  className={`h-2 w-2 rounded-full ${
                    isChecking ? 'bg-amber-500' : isHealthy ? 'bg-[#16A34A]' : 'bg-red-600'
                  }`}
                />
                <span className="hidden md:inline">{statusText}</span>
                <Settings className="w-4 h-4 text-slate-500" />
                <span className="hidden sm:inline">Workspace</span>
              </button>

              {settingsOpen && (
                <div className="absolute right-0 mt-1.5 w-80 bg-white border border-slate-200 rounded-xl shadow-lg p-4 z-40 space-y-3">
                  <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                    <span className="text-[14px] font-semibold text-slate-900">
                      Workspace &amp; Backend Status
                    </span>
                    <button
                      type="button"
                      onClick={refreshHealth}
                      className="inline-flex items-center gap-1 text-[12.5px] font-medium text-[#2563EB] hover:underline"
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                      Recheck
                    </button>
                  </div>
                  <div className="space-y-2 text-[13px]">
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Server Status</span>
                      <span
                        className={`font-medium ${
                          isChecking
                            ? 'text-amber-600'
                            : isHealthy
                              ? 'text-[#16A34A]'
                              : 'text-red-600'
                        }`}
                      >
                        {statusText}
                      </span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Active Dataset</span>
                      <span className="font-mono text-[12px] text-slate-900 truncate">
                        {selectedDatasetId || 'None'}
                      </span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Active Model</span>
                      <span className="font-mono text-[12px] text-slate-900 truncate">
                        {selectedModelId || 'None'}
                      </span>
                    </div>
                    <div className="flex justify-between gap-2 pt-2 border-t border-slate-100">
                      <span className="text-slate-500">API Endpoint</span>
                      <span className="font-mono text-[12px] text-slate-500 truncate">
                        {api.baseUrl}
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="md:hidden p-2 rounded-lg border border-slate-200 text-slate-800 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
              aria-label="Toggle navigation menu"
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Dedicated 8-Module Navigation Bar */}
        <div className="hidden md:block bg-white border-t border-slate-100">
          <nav
            className="max-w-7xl mx-auto px-4 sm:px-6 py-2 flex flex-wrap items-center gap-1.5"
            aria-label="Primary Navigation"
          >
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const theme = getModuleTheme(item.id);
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-current={active ? 'page' : undefined}
                  onClick={() => handleNavClick(item.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[13.5px] font-medium border transition-all whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                    active
                      ? theme.navActive
                      : 'text-slate-600 border-transparent hover:text-slate-900 hover:bg-[#F4F6FA]'
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 shrink-0 ${
                      active ? theme.textAccent : 'text-slate-400'
                    }`}
                  />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Active Context Strip */}
        <div className="bg-[#F4F6FA] border-t border-slate-200 px-4 sm:px-6 py-2">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2 text-[12.5px] text-slate-600">
            <div className="flex flex-wrap items-center gap-3 min-w-0">
              <span className="inline-flex items-center gap-1.5">
                <Database className="w-3.5 h-3.5 text-[#0D9488]" />
                <span>Active dataset:</span>
                <span className="font-mono text-[12px] text-slate-900 bg-white border border-slate-200 px-2 py-0.5 rounded-md truncate max-w-[220px]">
                  {selectedDatasetId || 'None selected'}
                </span>
              </span>
              <span className="hidden sm:inline text-slate-300">|</span>
              <span className="inline-flex items-center gap-1.5">
                <Brain className="w-3.5 h-3.5 text-[#7C3AED]" />
                <span>Active model:</span>
                <span className="font-mono text-[12px] text-slate-900 bg-white border border-slate-200 px-2 py-0.5 rounded-md truncate max-w-[220px]">
                  {selectedModelId || 'None trained yet'}
                </span>
              </span>
            </div>
            <div className="hidden sm:flex items-center gap-1.5">
              <CheckCircle2
                className={`w-4 h-4 ${isHealthy ? 'text-[#16A34A]' : 'text-red-600'}`}
              />
              <span className="font-medium">
                {isChecking ? 'Checking server...' : isHealthy ? 'Backend Ready' : 'Server Offline'}
              </span>
            </div>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden bg-white border-t border-slate-200 px-4 py-3 space-y-3">
            <div className="relative sm:hidden">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search modules, datasets, or models..."
                className="w-full pl-9 pr-3 py-2 text-[14px] bg-[#F4F6FA] border border-slate-200 rounded-lg text-slate-900"
              />
              {searchQuery.trim() && (
                <div className="mt-1 bg-white border border-slate-200 rounded-lg py-1">
                  {searchResults.length > 0 ? (
                    searchResults.map((res, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => res.onSelect()}
                        className="w-full px-3 py-2 text-left text-[13px] hover:bg-slate-50 flex justify-between"
                      >
                        <span className="truncate">{res.label}</span>
                        <span className="text-slate-500 shrink-0 ml-2">{res.type}</span>
                      </button>
                    ))
                  ) : (
                    <div className="px-3 py-2 text-[13px] text-slate-500">No matches.</div>
                  )}
                </div>
              )}
            </div>
            <nav className="grid grid-cols-2 gap-1.5" aria-label="Mobile Navigation">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const theme = getModuleTheme(item.id);
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-current={active ? 'page' : undefined}
                    onClick={() => handleNavClick(item.id)}
                    className={`flex items-center gap-2 px-3 py-2 rounded-lg text-[13.5px] font-medium text-left border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                      active
                        ? theme.navActive
                        : 'text-slate-700 bg-[#F4F6FA] border-transparent hover:bg-slate-200/60'
                    }`}
                  >
                    <Icon className={`w-4 h-4 shrink-0 ${active ? theme.textAccent : 'text-slate-500'}`} />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>
        )}
      </header>

      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 py-6">{children}</main>

      <footer className="bg-white border-t border-slate-200 mt-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-[12.5px] text-slate-500">
          <div className="space-y-1">
            <div className="font-semibold text-[13.5px] text-slate-800">
              An Integrated AI-Powered Multimodal Intelligence &amp; Decision Support Platform
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1.5">
                <span
                  className={`h-2 w-2 rounded-full ${
                    isChecking ? 'bg-amber-500' : isHealthy ? 'bg-[#16A34A]' : 'bg-red-600'
                  }`}
                />
                Server: {statusText}
              </span>
              <span>•</span>
              <span>Datasets: {datasets.length}</span>
              <span>•</span>
              <span>Saved Models: {models.length}</span>
              <button
                type="button"
                onClick={refreshHealth}
                className="text-[#2563EB] hover:underline inline-flex items-center gap-1 font-medium"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Refresh Status
              </button>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-[13px]">
            {NAV_ITEMS.slice(0, 6).map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectTab(item.id)}
                className="hover:text-[#2563EB] transition-colors font-medium"
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      </footer>
    </div>
  );
}
