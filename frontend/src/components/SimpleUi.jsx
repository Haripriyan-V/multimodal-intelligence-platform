import React, { useState } from 'react';
import { ChevronDown, ChevronRight, HelpCircle, Info, Lightbulb } from 'lucide-react';
import { getModuleTheme } from '../utils/theme';

export function HelpTooltip({ text }) {
  const [open, setOpen] = useState(false);
  if (!text) return null;
  return (
    <span className="relative inline-flex items-center align-middle">
      <button
        type="button"
        onClick={() => setOpen((p) => !p)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        aria-label="More information"
        className="text-slate-400 hover:text-slate-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] rounded-full"
      >
        <HelpCircle className="w-3.5 h-3.5" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 w-60 p-2.5 rounded-lg bg-slate-900 text-white text-[11px] leading-relaxed shadow-lg z-40 pointer-events-none"
        >
          {text}
        </span>
      )}
    </span>
  );
}

export function PageIntro({
  moduleId = 'overview',
  icon: Icon,
  badge,
  title,
  description,
  example,
  helpText,
  guide = null,
}) {
  const theme = getModuleTheme(moduleId);
  const [guideOpen, setGuideOpen] = useState(false);

  return (
    <div
      className={`bg-white border border-slate-200 ${theme.topBar} rounded-xl shadow-sm p-5 sm:p-6 space-y-4`}
    >
      <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
        <div className="flex items-start gap-3.5">
          {Icon && (
            <span
              className={`h-11 w-11 rounded-xl ${theme.iconBg} flex items-center justify-center shrink-0 border ${theme.border}`}
            >
              <Icon className="w-5 h-5" />
            </span>
          )}
          <div className="space-y-1">
            {badge && (
              <span
                className={`inline-block text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${theme.badge}`}
              >
                {badge}
              </span>
            )}
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">{title}</h1>
            <p className="text-sm text-slate-600 leading-relaxed max-w-3xl">{description}</p>
          </div>
        </div>

        {guide && (
          <button
            type="button"
            onClick={() => setGuideOpen((p) => !p)}
            aria-expanded={guideOpen}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium shrink-0 transition-colors ${theme.badge} hover:opacity-90`}
          >
            <HelpCircle className="w-3.5 h-3.5" />
            {guideOpen ? 'Hide Beginner Guide' : 'How Does This Tool Work?'}
          </button>
        )}
      </div>

      {(example || helpText) && (
        <div
          className={`flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-5 text-xs text-slate-700 ${theme.softBg} border ${theme.border} rounded-lg px-4 py-2.5`}
        >
          {example && (
            <div className="flex items-start sm:items-center gap-2">
              <Lightbulb className={`w-4 h-4 ${theme.textAccent} shrink-0 mt-0.5 sm:mt-0`} />
              <span>
                <strong className="text-slate-900 font-semibold">Example: </strong>
                {example}
              </span>
            </div>
          )}
          {helpText && (
            <div className="flex items-start sm:items-center gap-2">
              <Info className="w-4 h-4 text-slate-500 shrink-0 mt-0.5 sm:mt-0" />
              <span>{helpText}</span>
            </div>
          )}
        </div>
      )}

      {guide && guideOpen && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 pt-1">
          {[
            { q: '1. What is this?', a: guide.what },
            { q: '2. Why is it useful?', a: guide.why },
            { q: '3. What to upload / enter?', a: guide.input },
            { q: '4. What happens next?', a: guide.process },
            { q: '5. How to read results?', a: guide.result },
          ].map((item) => (
            <div
              key={item.q}
              className="bg-[#F4F6FA] border border-slate-200 rounded-lg p-3 space-y-1 text-xs"
            >
              <div className="font-semibold text-slate-900">{item.q}</div>
              <p className="text-slate-600 leading-relaxed">{item.a}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ModuleCard({
  moduleId = 'overview',
  icon: Icon,
  title,
  subtitle,
  action,
  children,
  className = '',
}) {
  const theme = getModuleTheme(moduleId);
  return (
    <section
      className={`bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden ${className}`}
    >
      <div
        className={`${theme.softBg} px-5 py-3.5 border-b ${theme.border} flex flex-wrap items-center justify-between gap-3`}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          {Icon && (
            <span
              className={`h-7 w-7 rounded-lg ${theme.iconBg} flex items-center justify-center shrink-0`}
            >
              <Icon className="w-4 h-4" />
            </span>
          )}
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-slate-900 truncate">{title}</h2>
            {subtitle && <p className="text-[11px] text-slate-600">{subtitle}</p>}
          </div>
        </div>
        {action && <div className="shrink-0">{action}</div>}
      </div>
      <div>{children}</div>
    </section>
  );
}

export function AdvancedSection({
  title = 'Advanced & Technical Details',
  children,
  defaultOpen = false,
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="border border-slate-200 rounded-xl bg-white overflow-hidden shadow-sm">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="w-full px-4 py-2.5 bg-slate-50 hover:bg-slate-100 text-left flex items-center justify-between gap-2 text-xs font-medium text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
      >
        <span>{title}</span>
        {open ? (
          <ChevronDown className="w-4 h-4 text-slate-500 shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-slate-500 shrink-0" />
        )}
      </button>
      {open && <div className="p-4 border-t border-slate-200 space-y-3">{children}</div>}
    </div>
  );
}

export function PlainSummaryBox({
  moduleId = 'overview',
  title = 'Summary in Plain English',
  subtitle,
  children,
}) {
  const theme = getModuleTheme(moduleId);
  return (
    <div className={`${theme.softBg} border ${theme.border} rounded-xl p-4 space-y-1.5 text-xs text-slate-800 shadow-sm`}>
      <div className={`font-semibold text-sm ${theme.textAccent}`}>{title}</div>
      {subtitle && <p className="text-slate-600">{subtitle}</p>}
      <div className="space-y-1 leading-relaxed">{children}</div>
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700"
    >
      {message}
    </div>
  );
}

export function EmptyHint({ title, description }) {
  return (
    <div className="bg-white border border-dashed border-slate-300 rounded-xl p-6 text-center space-y-1.5 shadow-sm">
      <div className="text-sm font-semibold text-slate-800">{title}</div>
      <p className="text-xs text-slate-500 max-w-xl mx-auto">{description}</p>
    </div>
  );
}
