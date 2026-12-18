import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  Download,
  FileText,
  KeyRound,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { downloadTextFile } from '../utils/formatters';
import {
  AdvancedSection,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';

const PROVIDER_LABELS = {
  auto: 'Auto (Use Best Configured Key)',
  gemini: 'Google Gemini',
  groq: 'Groq Cloud',
  openrouter: 'OpenRouter',
  ollama: 'Ollama (Local)',
  openai: 'OpenAI (GPT)',
  huggingface: 'Hugging Face Router',
};

export default function GenAiPage() {
  const {
    selectedDatasetId,
    selectedModelId,
    nlpResult,
    visionResult,
    decisionReport,
  } = usePlatform();

  const [capabilities, setCapabilities] = useState(null);
  const [provider, setProvider] = useState('auto');
  const [sessionId] = useState(() => `sess_${Date.now().toString(36)}`);
  const [query, setQuery] = useState(
    'What are the most important findings, risks, and next steps from my uploaded information?'
  );
  const [attachDataset, setAttachDataset] = useState(true);
  const [attachModel, setAttachModel] = useState(true);
  const [attachNlp, setAttachNlp] = useState(true);
  const [attachVision, setAttachVision] = useState(true);
  const [attachDecision, setAttachDecision] = useState(true);

  const [assistantResult, setAssistantResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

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

  const handleAsk = async (customQuery = null, mode = 'assistant') => {
    const q = (customQuery ?? query).trim();
    if (!q) return;
    setError('');
    setLoading(true);
    try {
      const res = await api.runGenAiAssistant({
        query: q,
        provider,
        enable_fallback: provider === 'auto',
        session_id: sessionId,
        explanation_mode: mode,
        dataset_id: attachDataset && selectedDatasetId ? selectedDatasetId : null,
        model_id: attachModel && selectedModelId ? selectedModelId : null,
        nlp_result: attachNlp ? nlpResult : null,
        vision_result: attachVision ? visionResult : null,
        decision_report: attachDecision ? decisionReport : null,
      });
      setAssistantResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    await api.clearGenAiSession(sessionId).catch(() => {});
    setAssistantResult(null);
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
  const attachedSummary = [
    attachDataset && selectedDatasetId ? 'Dataset' : null,
    attachModel && selectedModelId ? 'ML Model' : null,
    attachNlp && nlpResult ? 'NLP Results' : null,
    attachVision && visionResult ? 'Vision Results' : null,
    attachDecision && decisionReport ? 'Decision Report' : null,
  ].filter(Boolean);

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="genai"
        icon={Bot}
        badge="Generative AI & Document RAG"
        title="Ask AI Questions (Generative AI)"
        description="Ask questions about your datasets, predictions, images, and uploaded documents using grounded AI providers and FAISS vector retrieval."
        example="Click a quick prompt below to summarize your dataset, or upload PDF/Word/text files to ask cited questions."
        helpText="Active workspace data is attached automatically. API keys stay strictly on the server—never exposed in the browser."
        guide={{
          what: 'A grounded AI assistant + multi-document FAISS RAG Q&A engine.',
          why: 'Explains technical metrics in plain English and answers questions from your files.',
          input: 'Type a question, pick a quick prompt, or upload documents (.txt, .docx, .pdf).',
          process: 'Attaches verified stats or FAISS passages and calls your configured LLM provider.',
          result: 'Clear answer with source citations—or an honest notice if no key or evidence exists.',
        }}
      />

      {/* Provider Configuration Status (No Secrets Shown) */}
      {providers.length > 0 && (
        <ModuleCard
          moduleId="genai"
          icon={KeyRound}
          title="Provider Configuration Status"
          subtitle="Keys are checked securely on the FastAPI backend (.env). Secret values are never displayed."
        >
          <div className="p-4 flex flex-wrap gap-2 text-xs">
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

      {/* AI Assistant & Content Generation */}
      <ModuleCard
        moduleId="genai"
        icon={Bot}
        title="AI Assistant & Cross-Module Explanation"
        subtitle={`Context attached: ${
          attachedSummary.length > 0 ? attachedSummary.join(', ') : 'None selected'
        }`}
        action={
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700"
          >
            <Trash2 className="w-3 h-3" />
            New Conversation
          </button>
        }
      >
        <div className="p-5 space-y-4">
          <div className="space-y-1.5">
            <div className="text-xs font-semibold text-slate-800">Quick Prompts &amp; Content Generation</div>
            <div className="flex flex-wrap gap-2">
              {[
                {
                  label: 'Summarize my spreadsheet',
                  q: 'Explain the dataset overview, missing values, and strongest patterns in simple language.',
                  mode: 'eda_explanation',
                },
                {
                  label: 'Explain my ML model',
                  q: 'Explain how well the prediction model performs, which columns matter most, and any limitations.',
                  mode: 'ml_explanation',
                },
                {
                  label: 'Explain text findings',
                  q: 'Explain the main sentiment, entities, and takeaways from the text analysis.',
                  mode: 'nlp_explanation',
                },
                {
                  label: 'Draft executive brief',
                  q: 'Draft a clear non-technical summary of key risks and recommended actions.',
                  mode: 'decision_brief',
                },
              ].map((preset) => (
                <button
                  key={preset.mode}
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setQuery(preset.q);
                    handleAsk(preset.q, preset.mode);
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-50/70 border border-violet-200 hover:bg-violet-100/70 text-xs font-medium text-[#6D28D9]"
                >
                  <Sparkles className="w-3.5 h-3.5 text-[#8B5CF6]" />
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-col md:flex-row gap-2.5">
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              aria-label="Select AI Provider"
              className="bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-900 md:w-60 shrink-0"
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
              aria-label="Your question"
              placeholder="Ask anything about your uploaded data or results..."
              className="flex-1 bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-900 focus:outline-none focus:border-[#8B5CF6]"
            />
            <button
              type="button"
              disabled={loading || !query.trim()}
              onClick={() => handleAsk()}
              className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-[#8B5CF6] hover:bg-violet-700 text-xs font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
              {loading ? 'Thinking...' : 'Ask AI'}
            </button>
          </div>

          <AdvancedSection title="Context Options (Choose which module outputs to attach)">
            <div className="flex flex-wrap gap-3 text-xs text-slate-800">
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={attachDataset}
                  onChange={(e) => setAttachDataset(e.target.checked)}
                />
                Dataset
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={attachModel}
                  onChange={(e) => setAttachModel(e.target.checked)}
                />
                ML Model
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={attachNlp}
                  onChange={(e) => setAttachNlp(e.target.checked)}
                />
                NLP Results
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={attachVision}
                  onChange={(e) => setAttachVision(e.target.checked)}
                />
                Vision Results
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={attachDecision}
                  onChange={(e) => setAttachDecision(e.target.checked)}
                />
                Decision Report
              </label>
            </div>
          </AdvancedSection>

          <ErrorBanner message={error} />
        </div>
      </ModuleCard>

      {assistantResult && (
        <ModuleCard
          moduleId="genai"
          icon={Bot}
          title="AI Assistant Response"
          action={
            assistantResult.response && (
              <button
                type="button"
                onClick={() => downloadTextFile('ai_explanation.txt', assistantResult.response)}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-800"
              >
                <Download className="w-3.5 h-3.5 text-[#8B5CF6]" />
                Save Answer
              </button>
            )
          }
        >
          <div className="p-5 space-y-4 text-xs">
            {assistantResult.status === 'api_key_required' || assistantResult.status === 'provider_error' ? (
              <div className="space-y-3">
                <PlainSummaryBox
                  moduleId="genai"
                  title={
                    assistantResult.status === 'api_key_required'
                      ? 'Live AI Key Required'
                      : 'AI Provider Returned a Connection or Quota Notice'
                  }
                >
                  <p>
                    {assistantResult.status === 'api_key_required'
                      ? 'An external API key is not configured for that provider, so no fake response was generated.'
                      : 'The provider key is set, but the external API could not complete the request right now. No fake response was generated.'}
                  </p>
                  <p className="text-slate-600">{assistantResult.configuration_instructions}</p>
                </PlainSummaryBox>

                {assistantResult.grounded_context && (
                  <AdvancedSection title="View verified data context prepared for AI">
                    <pre className="bg-[#F4F6FA] border border-slate-200 rounded-lg p-3 text-slate-800 overflow-x-auto max-h-72">
                      {JSON.stringify(assistantResult.grounded_context, null, 2)}
                    </pre>
                  </AdvancedSection>
                )}
              </div>
            ) : (
              <div className="space-y-3">
                <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200 text-sm text-slate-900 whitespace-pre-wrap leading-relaxed">
                  {assistantResult.response}
                </div>
                <div className="flex flex-wrap gap-3 text-[11px] text-slate-500">
                  <span>Provider: {assistantResult.provider_status?.provider}</span>
                  <span>•</span>
                  <span>Model: {assistantResult.provider_status?.model_name}</span>
                  {assistantResult.history?.length > 0 && (
                    <>
                      <span>•</span>
                      <span>Conversation turns: {assistantResult.history.length}</span>
                    </>
                  )}
                </div>
              </div>
            )}
          </div>
        </ModuleCard>
      )}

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
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-violet-200 bg-white hover:bg-violet-50 text-xs font-medium text-slate-800 cursor-pointer"
            >
              {ragUploading ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin text-[#8B5CF6]" />
              ) : (
                <Upload className="w-3.5 h-3.5 text-[#8B5CF6]" />
              )}
              {ragUploading ? 'Indexing...' : 'Upload Documents'}
            </label>
            {(ragDocsInfo?.total_documents || 0) > 0 && (
              <button
                type="button"
                onClick={handleRagClear}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-red-50 text-xs font-medium text-red-600"
              >
                <Trash2 className="w-3 h-3" />
                Clear Docs
              </button>
            )}
          </div>
        }
      >
        <div className="p-5 space-y-4 text-xs">
          <div className="flex flex-wrap items-center gap-2 text-slate-600">
            <span>
              Indexed documents: <strong className="text-slate-900">{ragDocsInfo?.total_documents || 0}</strong>
            </span>
            <span>•</span>
            <span>
              Searchable chunks: <strong className="text-slate-900">{ragDocsInfo?.total_chunks || 0}</strong>
            </span>
            {ragDocsInfo?.documents?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 w-full pt-1">
                {ragDocsInfo.documents.map((doc) => (
                  <span
                    key={doc.doc_id}
                    className="px-2.5 py-0.5 rounded-full bg-violet-50 border border-violet-200 text-[#6D28D9] font-medium"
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
              className="flex-1 bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-900 focus:outline-none focus:border-[#8B5CF6]"
            />
            <button
              type="submit"
              disabled={ragLoading || !ragQuery.trim() || (ragDocsInfo?.total_chunks || 0) === 0}
              className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-[#8B5CF6] hover:bg-violet-700 text-xs font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {ragLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
              {ragLoading ? 'Retrieving...' : 'Ask Documents'}
            </button>
          </form>

          <ErrorBanner message={ragError} />

          {ragResult && (
            <div className="space-y-3 pt-1">
              {ragResult.status === 'completed' ? (
                <div className="p-4 rounded-xl bg-[#F4F6FA] border border-slate-200 text-sm text-slate-900 whitespace-pre-wrap leading-relaxed">
                  {ragResult.answer}
                </div>
              ) : ragResult.status === 'insufficient_evidence' ? (
                <PlainSummaryBox moduleId="genai" title="Insufficient Evidence in Uploaded Documents">
                  <p>{ragResult.answer}</p>
                </PlainSummaryBox>
              ) : (
                <PlainSummaryBox moduleId="genai" title="Retrieved Document Excerpts">
                  <p>{ragResult.configuration_instructions}</p>
                  {ragResult.retrieved_excerpt_preview && (
                    <p className="mt-1 p-2.5 rounded-lg bg-white border border-violet-200 text-slate-800">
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
                        className="p-3 rounded-xl bg-[#F4F6FA] border border-slate-200 space-y-1"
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
                <div className="text-slate-600 space-y-1">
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
