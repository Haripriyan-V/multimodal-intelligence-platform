import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  Check,
  Copy,
  Download,
  FileText,
  Image as ImageIcon,
  KeyRound,
  Layers,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { downloadTextFile, formatLabel } from '../utils/formatters';
import {
  AdvancedSection,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';
import MarkdownRenderer, { formatMarkdownForCopy } from '../components/MarkdownRenderer';

const PROVIDER_LABELS = {
  auto: 'Auto (Best Available Provider)',
  gemini: 'Google Gemini',
  groq: 'Groq Cloud',
  openrouter: 'OpenRouter',
  ollama: 'Ollama (Local)',
  openai: 'OpenAI (GPT)',
  huggingface: 'Hugging Face Router',
};

const ASSISTANT_MODES = [
  { id: 'auto', label: 'Auto Mode', desc: 'Automatically routes general questions vs. platform modules' },
  { id: 'general_ai', label: 'General AI', desc: 'Direct LLM answers without requiring any dataset' },
  { id: 'data_science', label: 'Data Science', desc: 'Explain EDA, missing values, correlations, and stats' },
  { id: 'machine_learning', label: 'Machine Learning', desc: 'Compare models, explain metrics, or run predictions' },
  { id: 'nlp', label: 'NLP', desc: 'Analyze text sentiment, entities, keywords, and summaries' },
  { id: 'computer_vision', label: 'Computer Vision', desc: 'Analyze plant leaves, YOLO detections, and segments' },
  { id: 'document_rag', label: 'Document AI / RAG', desc: 'Search uploaded PDF, DOCX, TXT, and MD files' },
  { id: 'cross_module', label: 'Cross-Module', desc: 'Synthesize selected DS, ML, NLP, and Vision outputs' },
  { id: 'decision_support', label: 'Decision Support', desc: 'Compare alternatives and generate evidence-backed plans' },
];

const DECISION_PRIORITIES = ['accuracy', 'risk', 'cost', 'time', 'performance', 'sustainability'];

const QUICK_PROMPTS = [
  {
    label: 'What is AI? (General)',
    q: 'What is artificial intelligence and how does it differ from traditional programming?',
    mode: 'general_ai',
  },
  {
    label: 'Python Decorators (Code)',
    q: 'Explain Python decorators with a concise practical example.',
    mode: 'general_ai',
  },
  {
    label: 'Summarize Dataset',
    q: 'What are the most important findings, missing values, and correlations in my dataset?',
    mode: 'data_science',
  },
  {
    label: 'Compare Trained Models',
    q: 'Compare the machine learning models I trained and explain why the top model performs better.',
    mode: 'machine_learning',
  },
  {
    label: 'Analyze Review Sentiment',
    q: 'Analyze the sentiment of this customer review: "Delivery was super fast and build quality is great, though setup took longer than expected."',
    mode: 'nlp',
  },
  {
    label: 'Cross-Module Next Steps',
    q: 'Based on my dataset analysis, machine learning predictions, NLP, and vision results, explain overall findings and recommend next steps.',
    mode: 'cross_module',
  },
];

export default function GenAiPage() {
  const {
    selectedDatasetId,
    selectedModelId,
    nlpResult,
    visionResult,
    decisionReport,
    setDecisionReport,
  } = usePlatform();

  const [capabilities, setCapabilities] = useState(null);
  const [assistantMode, setAssistantMode] = useState('auto');
  const [provider, setProvider] = useState('auto');
  const [sessionId, setSessionId] = useState(() => `sess_${Date.now().toString(36)}`);
  const [query, setQuery] = useState('');

  // Context selection (never forces general questions to attach workspace data)
  const [selectedModules, setSelectedModules] = useState({
    data_science: true,
    machine_learning: true,
    nlp: false,
    computer_vision: false,
    decision_support: false,
  });
  const [priorities, setPriorities] = useState(['accuracy', 'risk', 'cost', 'time']);
  const [attachedImage, setAttachedImage] = useState(null);
  const [attachedImagePreview, setAttachedImagePreview] = useState('');
  const [inlineText, setInlineText] = useState('');

  const [messages, setMessages] = useState([]);
  const [latestResult, setLatestResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copiedIdx, setCopiedIdx] = useState(null);

  const imageInputRef = useRef(null);
  const ragFileInputRef = useRef(null);
  const [ragDocsInfo, setRagDocsInfo] = useState(null);
  const [ragUploading, setRagUploading] = useState(false);
  const [ragQuery, setRagQuery] = useState('');
  const [ragLoading, setRagLoading] = useState(false);
  const [ragResult, setRagResult] = useState(null);
  const [ragError, setRagError] = useState('');

  useEffect(() => {
    api
      .getAiCapabilities()
      .then((res) => setCapabilities(res))
      .catch(() => {});
    api
      .listRagDocuments('default')
      .then((res) => setRagDocsInfo(res))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (nlpResult) {
      setSelectedModules((prev) => ({ ...prev, nlp: true }));
    }
  }, [nlpResult]);

  useEffect(() => {
    if (visionResult) {
      setSelectedModules((prev) => ({ ...prev, computer_vision: true }));
    }
  }, [visionResult]);

  useEffect(() => {
    if (decisionReport) {
      setSelectedModules((prev) => ({ ...prev, decision_support: true }));
    }
  }, [decisionReport]);

  const toggleModule = (modKey) => {
    setSelectedModules((prev) => ({ ...prev, [modKey]: !prev[modKey] }));
  };

  const togglePriority = (prio) => {
    setPriorities((prev) =>
      prev.includes(prio) ? (prev.length > 1 ? prev.filter((p) => p !== prio) : prev) : [...prev, prio]
    );
  };

  const handleAsk = async (customQuery = null, customMode = null) => {
    const q = (customQuery ?? query).trim();
    const activeMode = customMode ?? assistantMode;
    if (!q) return;

    setError('');
    setLoading(true);

    const activeSelectedMods = Object.entries(selectedModules)
      .filter(([, enabled]) => enabled)
      .map(([key]) => key);

    try {
      let res;
      if (attachedImage) {
        const fd = new FormData();
        fd.append('query', q);
        fd.append('mode', activeMode);
        fd.append('provider', provider);
        fd.append('enable_fallback', String(provider === 'auto'));
        fd.append('session_id', sessionId);
        if (activeMode !== 'auto' && activeMode !== 'general_ai' && activeSelectedMods.length > 0) {
          fd.append('selected_modules', activeSelectedMods.join(','));
        }
        if (selectedModules.data_science && selectedDatasetId) {
          fd.append('dataset_id', selectedDatasetId);
        }
        if (selectedModules.machine_learning && selectedModelId) {
          fd.append('model_id', selectedModelId);
        }
        if (inlineText.trim()) {
          fd.append('text_input', inlineText.trim());
        }
        fd.append('collection_id', 'default');
        fd.append('priorities', priorities.join(','));
        fd.append('image_file', attachedImage);
        if ((selectedModules.nlp || activeMode === 'auto') && nlpResult) {
          fd.append('nlp_result_json', JSON.stringify(nlpResult));
        }
        if ((selectedModules.decision_support || activeMode === 'auto') && decisionReport) {
          fd.append('decision_report_json', JSON.stringify(decisionReport));
        }
        res = await api.runGenAiAssistantUpload(fd);
      } else {
        res = await api.runGenAiAssistant({
          query: q,
          mode: activeMode,
          provider,
          enable_fallback: provider === 'auto',
          session_id: sessionId,
          selected_modules:
            activeMode === 'auto' || activeMode === 'general_ai' ? [] : activeSelectedMods,
          dataset_id: selectedModules.data_science && selectedDatasetId ? selectedDatasetId : null,
          model_id: selectedModules.machine_learning && selectedModelId ? selectedModelId : null,
          text_input: inlineText.trim() || null,
          nlp_result: (selectedModules.nlp || activeMode === 'auto') ? nlpResult : null,
          vision_result: (selectedModules.computer_vision || activeMode === 'auto') ? visionResult : null,
          decision_report: (selectedModules.decision_support || activeMode === 'auto') ? decisionReport : null,
          collection_id: 'default',
          priorities,
        });
      }

      setLatestResult(res);
      if (res.module_outputs?.decision_support) {
        setDecisionReport(res.module_outputs.decision_support);
      }

      setMessages((prev) => [
        ...prev,
        { role: 'user', content: q, mode: activeMode, hasImage: Boolean(attachedImage) },
        {
          role: 'assistant',
          content:
            res.response ||
            res.configuration_instructions ||
            'No text response was returned.',
          status: res.status,
          routing: res.routing,
          providerStatus: res.provider_status,
          moduleOutputs: res.module_outputs,
          moduleNotices: res.module_notices,
          groundedContext: res.grounded_context,
        },
      ]);

      if (!customQuery) {
        setQuery('');
      }
      if (attachedImage) {
        setAttachedImage(null);
        setAttachedImagePreview('');
        if (imageInputRef.current) imageInputRef.current.value = '';
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleNewConversation = async () => {
    await api.clearGenAiSession(sessionId).catch(() => {});
    setSessionId(`sess_${Date.now().toString(36)}`);
    setMessages([]);
    setLatestResult(null);
    setError('');
  };

  const handleCopyMessage = (text, idx) => {
    const cleanText = formatMarkdownForCopy(text);
    navigator.clipboard?.writeText(cleanText).then(() => {
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1800);
    });
  };

  const handleRagUpload = async (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;
    setRagError('');
    setRagUploading(true);
    try {
      const fd = new FormData();
      files.forEach((f) => fd.append('files', f));
      fd.append('collection_id', 'default');
      await api.uploadRagDocuments(fd);
      const list = await api.listRagDocuments('default');
      setRagDocsInfo(list);
    } catch (err) {
      setRagError(err.message);
    } finally {
      setRagUploading(false);
      if (ragFileInputRef.current) ragFileInputRef.current.value = '';
    }
  };

  const handleRagClear = async () => {
    setRagError('');
    try {
      await api.clearRagDocuments('default');
      const list = await api.listRagDocuments('default');
      setRagDocsInfo(list);
      setRagResult(null);
    } catch (err) {
      setRagError(err.message);
    }
  };

  const handleRagAsk = async (e) => {
    e.preventDefault();
    if (!ragQuery.trim()) return;
    setRagError('');
    setRagLoading(true);
    try {
      const res = await api.queryRagDocuments({
        question: ragQuery.trim(),
        collection_id: 'default',
        top_k: 4,
        provider,
        enable_fallback: true,
      });
      setRagResult(res);
    } catch (err) {
      setRagError(err.message);
    } finally {
      setRagLoading(false);
    }
  };

  const providers = capabilities?.generative_ai?.providers || [];
  const activeModeMeta = ASSISTANT_MODES.find((m) => m.id === assistantMode) || ASSISTANT_MODES[0];

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="genai"
        icon={Bot}
        badge="Unified AI Intelligence Hub"
        title="Unified Generative AI & Cross-Module Assistant"
        description="Ask general knowledge, coding, or conceptual questions directly without any dataset—or switch to Auto/module modes to inspect spreadsheets, trained ML models, text sentiment, plant disease images, uploaded documents, and Decision Support recommendations."
        example="Ask 'Explain Python decorators' directly, or upload a leaf photo and ask 'What disease is visible and what should we do next?'"
        helpText="Auto Mode decides whether to answer directly via LLM or invoke specialized platform modules. API keys stay strictly on the server."
        guide={{
          what: 'Central conversational intelligence connecting General AI, DS, ML, NLP, Vision, FAISS RAG, and Decision Support.',
          why: 'Eliminates forced dataset dependency while letting you synthesize outputs across every AI modality.',
          input: 'Ask any question, select an assistant mode, attach an image or paste text, or index documents.',
          process: 'Intent router dispatches only relevant modules, executes real inference, and grounds the LLM explanation.',
          result: 'Conversational thread with routing transparency, structured module evidence cards, and copy/export actions.',
        }}
      />

      {/* Provider Readiness Status */}
      {providers.length > 0 && (
        <ModuleCard
          moduleId="genai"
          icon={KeyRound}
          title="Provider Configuration Status"
          subtitle="Credentials are validated on the FastAPI backend (.env). Secret values are never exposed."
        >
          <div className="p-4 flex flex-wrap gap-2 text-[12.5px]">
            {providers.map((p) => (
              <span
                key={p.provider}
                className={`px-3 py-1 rounded-full border font-medium ${
                  p.configured
                    ? 'bg-green-50 text-green-800 border-green-200'
                    : 'bg-[#F4F6FA] text-slate-600 border-slate-200'
                }`}
              >
                {PROVIDER_LABELS[p.provider] || p.provider}:{' '}
                {p.configured ? 'Configured' : 'Not Configured'}
              </span>
            ))}
          </div>
        </ModuleCard>
      )}

      {/* Unified Conversational Assistant */}
      <ModuleCard
        moduleId="genai"
        icon={Bot}
        title="Unified AI Assistant"
        subtitle={activeModeMeta.desc}
        action={
          <button
            type="button"
            onClick={handleNewConversation}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13px] font-medium text-slate-700"
          >
            <Trash2 className="w-3.5 h-3.5" />
            New Conversation
          </button>
        }
      >
        <div className="p-5 space-y-4">
          {/* 9 Interaction Modes */}
          <div className="space-y-2">
            <div className="text-[13.5px] font-medium text-slate-800">Interaction Mode</div>
            <div className="flex flex-wrap gap-1.5">
              {ASSISTANT_MODES.map((m) => {
                const active = assistantMode === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setAssistantMode(m.id)}
                    className={`px-3 py-1.5 rounded-lg text-[13px] font-medium border transition-colors ${
                      active
                        ? 'bg-[#8B5CF6] text-white border-[#8B5CF6] shadow-sm'
                        : 'bg-white text-slate-700 border-slate-200 hover:bg-violet-50/70'
                    }`}
                  >
                    {m.label}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Quick Starters */}
          <div className="space-y-1.5">
            <div className="text-[13px] font-medium text-slate-700">Example Questions</div>
            <div className="flex flex-wrap gap-2">
              {QUICK_PROMPTS.map((preset, idx) => (
                <button
                  key={idx}
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setAssistantMode(preset.mode);
                    setQuery(preset.q);
                    handleAsk(preset.q, preset.mode);
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-50/70 border border-violet-200 hover:bg-violet-100/70 text-[12.5px] font-medium text-[#6D28D9]"
                >
                  <Sparkles className="w-3.5 h-3.5 text-[#8B5CF6]" />
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          {/* Chat Thread */}
          {messages.length > 0 && (
            <div className="space-y-3 max-h-[540px] overflow-y-auto p-3.5 rounded-xl bg-[#F4F6FA] border border-slate-200">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`rounded-xl p-4 space-y-2.5 ${
                    msg.role === 'user'
                      ? 'bg-violet-50 border border-violet-200 ml-4 sm:ml-10'
                      : 'bg-white border border-slate-200 mr-2 sm:mr-6 shadow-sm'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13px] font-semibold text-slate-900">
                        {msg.role === 'user' ? 'You' : 'AI Assistant'}
                      </span>
                      {msg.routing && (
                        <span className="text-[11.5px] font-medium px-2.5 py-0.5 rounded-full bg-violet-50 text-[#6D28D9] border border-violet-200">
                          {formatLabel(msg.routing.intent)}
                          {msg.routing.executed_modules?.length > 0
                            ? ` • ${msg.routing.executed_modules.map(formatLabel).join(', ')}`
                            : ' • Direct LLM'}
                        </span>
                      )}
                      {msg.hasImage && (
                        <span className="text-[11.5px] px-2 py-0.5 rounded-full bg-orange-50 text-[#C2410C] border border-orange-200">
                          Image Attached
                        </span>
                      )}
                    </div>
                    {msg.role === 'assistant' && msg.content && (
                      <button
                        type="button"
                        onClick={() => handleCopyMessage(msg.content, idx)}
                        className="inline-flex items-center gap-1 text-[12px] text-slate-500 hover:text-slate-800"
                      >
                        {copiedIdx === idx ? (
                          <Check className="w-3.5 h-3.5 text-[#16A34A]" />
                        ) : (
                          <Copy className="w-3.5 h-3.5" />
                        )}
                        {copiedIdx === idx ? 'Copied' : 'Copy'}
                      </button>
                    )}
                  </div>

                  {msg.role === 'assistant' ? (
                    <MarkdownRenderer content={msg.content} className="pt-0.5" />
                  ) : (
                    <p className="text-[14px] text-slate-900 whitespace-pre-wrap leading-[1.6]">
                      {msg.content}
                    </p>
                  )}

                  {msg.moduleNotices?.length > 0 && (
                    <div className="text-[12.5px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
                      {msg.moduleNotices.join(' ')}
                    </div>
                  )}

                  {/* Structured Module Output Highlights */}
                  {msg.moduleOutputs && Object.keys(msg.moduleOutputs).length > 0 && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 pt-1 text-[13px]">
                      {msg.moduleOutputs.computer_vision?.plant_disease && (
                        <div className="p-3 rounded-lg bg-orange-50/60 border border-orange-200 space-y-1">
                          <div className="font-semibold text-[#C2410C]">
                            Computer Vision (Plant Disease)
                          </div>
                          <div>
                            {msg.moduleOutputs.computer_vision.plant_disease.status === 'completed'
                              ? `${msg.moduleOutputs.computer_vision.plant_disease.plant_species} — ${msg.moduleOutputs.computer_vision.plant_disease.disease_name} (${Math.round(
                                  msg.moduleOutputs.computer_vision.plant_disease.confidence * 100
                                )}%)`
                              : msg.moduleOutputs.computer_vision.plant_disease.message}
                          </div>
                        </div>
                      )}

                      {msg.moduleOutputs.nlp?.sentiment && (
                        <div className="p-3 rounded-lg bg-pink-50/60 border border-pink-200 space-y-1">
                          <div className="font-semibold text-[#BE185D]">NLP Analysis</div>
                          <div>
                            Sentiment: <strong>{msg.moduleOutputs.nlp.sentiment.label}</strong> (
                            {Math.round((msg.moduleOutputs.nlp.sentiment.confidence || 0) * 100)}%) •
                            Language: {msg.moduleOutputs.nlp.language?.name || 'N/A'}
                          </div>
                        </div>
                      )}

                      {msg.moduleOutputs.machine_learning?.prediction && (
                        <div className="p-3 rounded-lg bg-purple-50/60 border border-purple-200 space-y-1">
                          <div className="font-semibold text-[#6D28D9]">Live ML Prediction</div>
                          <div>
                            {JSON.stringify(
                              msg.moduleOutputs.machine_learning.prediction.predictions?.slice(0, 2)
                            )}
                          </div>
                        </div>
                      )}

                      {msg.moduleOutputs.decision_support && (
                        <div className="p-3 rounded-lg bg-green-50/60 border border-green-200 space-y-1">
                          <div className="font-semibold text-[#15803D]">
                            Decision Support ({msg.moduleOutputs.decision_support.overall_risk_level?.toUpperCase()} Risk)
                          </div>
                          <div>
                            Recommended:{' '}
                            {msg.moduleOutputs.decision_support.alternatives_comparison?.recommended_alternative ||
                              msg.moduleOutputs.decision_support.recommendations?.[0]?.title}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {msg.providerStatus && (
                    <div className="flex flex-wrap gap-3 text-[12px] text-slate-500 pt-1">
                      <span>Provider: {msg.providerStatus.provider}</span>
                      <span>•</span>
                      <span>Model: {msg.providerStatus.model_name}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Attached Image Preview */}
          {attachedImagePreview && (
            <div className="p-3 rounded-xl bg-orange-50/60 border border-orange-200 flex items-center justify-between gap-3">
              <div className="flex items-center gap-3 min-w-0">
                <img
                  src={attachedImagePreview}
                  alt="Attached for vision assistant"
                  className="h-14 w-14 object-cover rounded-lg border border-orange-200 bg-white shrink-0"
                />
                <div className="text-[13px] min-w-0">
                  <div className="font-medium text-slate-900 truncate">{attachedImage?.name}</div>
                  <div className="text-slate-600">Will be analyzed by the Computer Vision pipeline</div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setAttachedImage(null);
                  setAttachedImagePreview('');
                  if (imageInputRef.current) imageInputRef.current.value = '';
                }}
                className="p-1.5 rounded-lg text-slate-500 hover:text-red-600 hover:bg-white"
                aria-label="Remove attached image"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* Message Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="flex flex-col md:flex-row gap-2.5"
          >
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              aria-label="Select AI Provider"
              className="bg-white border border-slate-200 rounded-lg px-3.5 py-2.5 text-[14px] text-slate-900 md:w-60 shrink-0"
            >
              {Object.entries(PROVIDER_LABELS).map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </select>

            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label="Ask the Unified AI Assistant"
              placeholder="Ask anything (general knowledge, code, dataset findings, ML models, text, or leaf image)..."
              className="flex-1 bg-white border border-slate-200 rounded-lg px-3.5 py-2.5 text-[14px] text-slate-900 focus:outline-none focus:border-[#8B5CF6]"
            />

            <input
              ref={imageInputRef}
              type="file"
              accept=".png,.jpg,.jpeg,.bmp,.webp"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setAttachedImage(f);
                setAttachedImagePreview(f ? URL.createObjectURL(f) : '');
              }}
              className="hidden"
              id="assistant-image-attach"
            />
            <label
              htmlFor="assistant-image-attach"
              className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13.5px] font-medium text-slate-700 cursor-pointer shrink-0"
              title="Attach image for Computer Vision analysis"
            >
              <ImageIcon className="w-4 h-4 text-[#EA580C]" />
              <span className="hidden sm:inline">Image</span>
            </label>

            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="inline-flex items-center justify-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#8B5CF6] hover:bg-violet-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50 shrink-0"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              {loading ? 'Thinking...' : 'Ask AI'}
            </button>
          </form>

          {/* Optional Cross-Module Context & Decision Criteria */}
          <AdvancedSection title="Cross-Module Context Selection, Inline Text & Decision Priorities">
            <div className="space-y-4">
              <div className="space-y-2">
                <div className="text-[13px] font-medium text-slate-800 flex items-center gap-1.5">
                  <Layers className="w-4 h-4 text-[#8B5CF6]" />
                  Eligible Workspace Modules (only used when relevant to your question or in Cross-Module mode)
                </div>
                <div className="flex flex-wrap gap-3 text-[13.5px] text-slate-800">
                  {[
                    ['data_science', `Dataset (${selectedDatasetId || 'none'})`],
                    ['machine_learning', `ML Model (${selectedModelId || 'auto'})`],
                    ['nlp', `NLP Session (${nlpResult ? 'ready' : 'live text'})`],
                    ['computer_vision', `Vision Session (${visionResult ? 'ready' : 'image'})`],
                    ['decision_support', `Decision Report (${decisionReport ? 'ready' : 'synthesize'})`],
                  ].map(([key, label]) => (
                    <label key={key} className="inline-flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={Boolean(selectedModules[key])}
                        onChange={() => toggleModule(key)}
                      />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-[13px] font-medium text-slate-800 mb-1.5">
                  Optional Text Passage for Live NLP Analysis
                </label>
                <textarea
                  rows={2}
                  value={inlineText}
                  onChange={(e) => setInlineText(e.target.value)}
                  placeholder="Optional: paste a review, article, or notes here to run sentiment, NER, and summarization..."
                  className="w-full bg-white border border-slate-200 rounded-lg p-2.5 text-[14px] text-slate-900"
                />
              </div>

              <div className="space-y-1.5">
                <div className="text-[13px] font-medium text-slate-800">
                  Decision Support Priorities
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {DECISION_PRIORITIES.map((p) => {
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
            </div>
          </AdvancedSection>

          <ErrorBanner message={error} />

          {latestResult?.response && (
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => downloadTextFile('ai_assistant_response.txt', latestResult.response)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13px] font-medium text-slate-800"
              >
                <Download className="w-4 h-4 text-[#8B5CF6]" />
                Export Latest Answer
              </button>
            </div>
          )}
        </div>
      </ModuleCard>

      {/* Multi-Document Understanding & Question Answering (FAISS RAG) */}
      <ModuleCard
        moduleId="genai"
        icon={FileText}
        title="Document Understanding & Question Answering (FAISS RAG)"
        subtitle="Upload multiple documents (.txt, .md, .csv, .docx, .pdf). Answers cite retrieved passages and refuse unsupported questions."
        action={
          <div className="flex items-center gap-2">
            <input
              ref={ragFileInputRef}
              type="file"
              multiple
              accept=".txt,.md,.csv,.docx,.pdf"
              onChange={handleRagUpload}
              className="hidden"
              id="rag-docs-upload"
            />
            <label
              htmlFor="rag-docs-upload"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-violet-200 bg-white hover:bg-violet-50 text-[13px] font-medium text-slate-800 cursor-pointer"
            >
              {ragUploading ? (
                <Loader2 className="w-4 h-4 animate-spin text-[#8B5CF6]" />
              ) : (
                <Upload className="w-4 h-4 text-[#8B5CF6]" />
              )}
              {ragUploading ? 'Indexing...' : 'Upload Documents'}
            </label>
            {(ragDocsInfo?.total_documents || 0) > 0 && (
              <button
                type="button"
                onClick={handleRagClear}
                className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-red-50 text-[13px] font-medium text-red-600"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Clear Docs
              </button>
            )}
          </div>
        }
      >
        <div className="p-5 space-y-4 text-[13.5px]">
          <div className="flex flex-wrap items-center gap-2 text-slate-600">
            <span>
              Indexed documents:{' '}
              <strong className="text-slate-900">{ragDocsInfo?.total_documents || 0}</strong>
            </span>
            <span>•</span>
            <span>
              Searchable chunks:{' '}
              <strong className="text-slate-900">{ragDocsInfo?.total_chunks || 0}</strong>
            </span>
            {ragDocsInfo?.documents?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 w-full pt-1">
                {ragDocsInfo.documents.map((doc) => (
                  <span
                    key={doc.doc_id}
                    className="px-2.5 py-0.5 rounded-full bg-violet-50 border border-violet-200 text-[#6D28D9] text-[12.5px] font-medium"
                  >
                    {doc.filename} ({doc.chunk_count} chunks)
                  </span>
                ))}
              </div>
            )}
          </div>

          <form onSubmit={handleRagAsk} className="flex flex-col sm:flex-row gap-2.5">
            <input
              type="text"
              value={ragQuery}
              onChange={(e) => setRagQuery(e.target.value)}
              placeholder="Ask a question grounded in your uploaded documents..."
              className="flex-1 bg-white border border-slate-200 rounded-lg px-3.5 py-2.5 text-[14px] text-slate-900 focus:outline-none focus:border-[#8B5CF6]"
            />
            <button
              type="submit"
              disabled={ragLoading || !ragQuery.trim() || (ragDocsInfo?.total_chunks || 0) === 0}
              className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#8B5CF6] hover:bg-violet-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {ragLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
              {ragLoading ? 'Retrieving...' : 'Ask Documents'}
            </button>
          </form>

          <ErrorBanner message={ragError} />

          {ragResult && (
            <div className="space-y-3 pt-1">
              {ragResult.status === 'completed' ? (
                <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200 space-y-2">
                  <div className="flex justify-end">
                    <button
                      type="button"
                      onClick={() => handleCopyMessage(ragResult.answer, 'rag')}
                      className="inline-flex items-center gap-1 text-[12px] text-slate-500 hover:text-slate-800"
                    >
                      {copiedIdx === 'rag' ? (
                        <Check className="w-3.5 h-3.5 text-[#16A34A]" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                      {copiedIdx === 'rag' ? 'Copied' : 'Copy'}
                    </button>
                  </div>
                  <MarkdownRenderer content={ragResult.answer} />
                </div>
              ) : ragResult.status === 'insufficient_evidence' ? (
                <PlainSummaryBox moduleId="genai" title="Insufficient Evidence in Uploaded Documents">
                  <p>{ragResult.answer}</p>
                </PlainSummaryBox>
              ) : (
                <PlainSummaryBox moduleId="genai" title="Retrieved Document Excerpts">
                  <p>{ragResult.configuration_instructions}</p>
                  {ragResult.retrieved_excerpt_preview && (
                    <p className="mt-1 p-3 rounded-lg bg-white border border-violet-200 text-slate-800">
                      <strong>Top matching passage:</strong> {ragResult.retrieved_excerpt_preview}
                    </p>
                  )}
                </PlainSummaryBox>
              )}

              {ragResult.sources?.length > 0 && (
                <div className="space-y-2">
                  <div className="font-semibold text-slate-900">Source Document Citations</div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {ragResult.sources.map((src) => (
                      <div
                        key={src.chunk_id}
                        className="p-3 rounded-xl bg-[#F4F6FA] border border-slate-200 space-y-1 text-[13px]"
                      >
                        <div className="flex justify-between font-semibold text-[#7C3AED]">
                          <span>
                            {src.filename} (Chunk #{src.chunk_index + 1})
                          </span>
                          <span className="font-mono text-slate-500">
                            Match: {Math.round(src.similarity * 100)}%
                          </span>
                        </div>
                        <p className="text-slate-600 line-clamp-3">{src.text}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <AdvancedSection title="Technical Details (Vector store & embedding engine)">
                <div className="text-[13px] text-slate-600 space-y-1">
                  <div>
                    Vector store: <span className="font-mono">{ragResult.vector_store}</span>
                  </div>
                  <div>
                    Embedding engine: <span className="font-mono">{ragResult.embedding_backend}</span>
                  </div>
                  {ragResult.embedding_fallback_reason && (
                    <div>Note: {ragResult.embedding_fallback_reason}</div>
                  )}
                </div>
              </AdvancedSection>
            </div>
          )}
        </div>
      </ModuleCard>
    </div>
  );
}
