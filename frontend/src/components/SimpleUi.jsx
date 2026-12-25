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
        <HelpCircle className="w-4 h-4" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 w-64 p-3 rounded-lg bg-slate-900 text-white text-[12px] leading-relaxed shadow-lg z-40 pointer-events-none"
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
          <div className="space-y-1.5">
            {badge && (
              <span
                className={`inline-block text-[12px] font-medium px-2.5 py-0.5 rounded-full border ${theme.badge}`}
              >
                {badge}
              </span>
            )}
            <h1 className="text-[20px] sm:text-[22px] font-semibold text-slate-900 tracking-tight leading-[1.3]">
              {title}
            </h1>
            <p className="text-[14px] text-slate-600 leading-[1.6] max-w-3xl">{description}</p>
          </div>
        </div>

        {guide && (
          <button
            type="button"
            onClick={() => setGuideOpen((p) => !p)}
            aria-expanded={guideOpen}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border text-[13px] font-medium shrink-0 transition-colors ${theme.badge} hover:opacity-90`}
          >
            <HelpCircle className="w-4 h-4" />
            {guideOpen ? 'Hide Beginner Guide' : 'How Does This Tool Work?'}
          </button>
        )}
      </div>

      {(example || helpText) && (
        <div
          className={`flex flex-col sm:flex-row sm:items-center gap-2.5 sm:gap-6 text-[13px] text-slate-700 ${theme.softBg} border ${theme.border} rounded-lg px-4 py-3 leading-[1.5]`}
        >
          {example && (
            <div className="flex items-start sm:items-center gap-2">
              <Lightbulb className={`w-4 h-4 ${theme.textAccent} shrink-0 mt-0.5 sm:mt-0`} />
              <span>
                <strong className="text-slate-900 font-medium">Example: </strong>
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
              className="bg-[#F4F6FA] border border-slate-200 rounded-lg p-3.5 space-y-1 text-[13px]"
            >
              <div className="font-medium text-slate-900">{item.q}</div>
              <p className="text-slate-600 leading-[1.5]">{item.a}</p>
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
              className={`h-8 w-8 rounded-lg ${theme.iconBg} flex items-center justify-center shrink-0`}
            >
              <Icon className="w-4 h-4" />
            </span>
          )}
          <div className="min-w-0">
            <h2 className="text-[16px] sm:text-[17px] font-semibold text-slate-900 leading-[1.35]">
              {title}
            </h2>
            {subtitle && (
              <p className="text-[13px] text-slate-600 leading-[1.45] mt-0.5">{subtitle}</p>
            )}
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
        className="w-full px-4 py-3 bg-slate-50 hover:bg-slate-100 text-left flex items-center justify-between gap-2 text-[13.5px] font-medium text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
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
    <div
      className={`${theme.softBg} border ${theme.border} rounded-xl p-4 sm:p-5 space-y-1.5 text-[14px] text-slate-800 shadow-sm`}
    >
      <div className={`font-semibold text-[15px] ${theme.textAccent}`}>{title}</div>
      {subtitle && <p className="text-[13px] text-slate-600 leading-[1.5]">{subtitle}</p>}
      <div className="space-y-1.5 leading-[1.6]">{children}</div>
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[13.5px] text-red-700 leading-[1.5]"
    >
      {message}
    </div>
  );
}

export function EmptyHint({ title, description }) {
  return (
    <div className="bg-white border border-dashed border-slate-300 rounded-xl p-6 text-center space-y-1.5 shadow-sm">
      <div className="text-[15px] font-semibold text-slate-800">{title}</div>
      <p className="text-[13.5px] text-slate-500 max-w-xl mx-auto leading-[1.55]">{description}</p>
    </div>
  );
}
