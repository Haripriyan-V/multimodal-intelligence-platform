import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  BarChart3,
  Bot,
  Brain,
  CheckCircle2,
  Download,
  Eye,
  Layers,
  Loader2,
  MessageSquareText,
  Play,
  ShieldCheck,
  SkipForward,
} from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import {
  describeMetricPlainly,
  downloadTextFile,
  formatLabel,
  formatMetricValue,
} from '../utils/formatters';
import {
  AdvancedSection,
  EmptyHint,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';
import MarkdownRenderer from '../components/MarkdownRenderer';
import { getModuleTheme } from '../utils/theme';

const MODALITY_OVERVIEW = [
  {
    id: 'data-science',
    title: 'Structured Data',
    icon: BarChart3,
    does: 'Profiles columns, blank cells, duplicates, outliers, and correlations.',
    input: 'Select a CSV or Excel spreadsheet.',
    output: 'Statistical summary & key dataset findings.',
    targetInputId: 'mm-dataset-select',
  },
  {
    id: 'machine-learning',
    title: 'Machine Learning',
    icon: Brain,
    does: 'Trains a category, number, or clustering model on your spreadsheet.',
    input: 'Choose prediction task & target column.',
    output: 'Real test metrics & feature importance.',
    targetInputId: 'mm-ml-section',
  },
  {
    id: 'nlp',
    title: 'Natural Language Processing',
    icon: MessageSquareText,
    does: 'Analyzes sentiment, extracts entities, summarizes, and classifies topics.',
    input: 'Paste text or upload .txt / .docx / .pdf.',
    output: 'Tone breakdown, entities, and topic match.',
    targetInputId: 'mm-text-input',
  },
  {
    id: 'vision',
    title: 'Computer Vision',
    icon: Eye,
    does: 'Recognizes scenes, boxes objects (YOLO), and inspects video frames.',
    input: 'Upload an image (.png/.jpg) or short video.',
    output: 'Top visual labels & annotated detection image.',
    targetInputId: 'mm-image-input',
  },
  {
    id: 'genai',
    title: 'Generative AI',
    icon: Bot,
    does: 'Synthesizes findings across all modalities into a plain-English narrative.',
    input: 'Auto-uses configured LLM key (no fake text).',
    output: 'Cross-modal executive summary.',
    targetInputId: 'mm-goal-input',
  },
  {
    id: 'decision-support',
    title: 'Decision Intelligence',
    icon: ShieldCheck,
    does: 'Assesses risk levels and produces evidence-backed recommendations.',
    input: 'Combines outputs from all executed checks.',
    output: 'Risk flags, suggestions & Markdown report.',
    targetInputId: 'mm-run-btn',
  },
];

export default function MultimodalPage() {
  const {
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    previewData,
    models,
    selectedModelId,
    multimodalResult,
    setMultimodalResult,
    setDecisionReport,
  } = usePlatform();

  const [scenarios, setScenarios] = useState([]);
  const [scenario, setScenario] = useState('business_intelligence');
  const [contextGoal, setContextGoal] = useState('Understand customer behavior and sales drivers');
  const [mlTaskType, setMlTaskType] = useState('');
  const [mlTargetColumn, setMlTargetColumn] = useState('');
  const [textInput, setTextInput] = useState(
    'Enterprise customers praised onboarding speed, while monthly subscribers reported billing confusion and delayed support tickets.'
  );
  const [textFile, setTextFile] = useState(null);
  const [imageFile, setImageFile] = useState(null);
  const [videoFile, setVideoFile] = useState(null);
  const [runDetection, setRunDetection] = useState(true);
  const [runSegmentation, setRunSegmentation] = useState(false);
  const [genaiProvider, setGenaiProvider] = useState('auto');

  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getMultimodalScenarios()
      .then((res) => setScenarios(res.scenarios || []))
      .catch(() => {});
  }, []);

  const handleScenarioChange = (id) => {
    setScenario(id);
    const found = scenarios.find((s) => s.id === id);
    if (found) {
      if (found.recommended_dataset && datasets.some((d) => d.dataset_id === found.recommended_dataset)) {
        setSelectedDatasetId(found.recommended_dataset);
      }
      if (found.sample_text) setTextInput(found.sample_text);
      if (found.recommended_task) setMlTaskType(found.recommended_task);
      if (found.recommended_target) setMlTargetColumn(found.recommended_target);
      setContextGoal(found.name);
    }
  };

  const focusElement = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      el.focus?.();
    }
  };

  const handleRunMultimodal = async (e) => {
    e.preventDefault();
    setError('');
    setRunning(true);
    try {
      const fd = new FormData();
      fd.append('scenario', scenario);
      if (contextGoal.trim()) fd.append('context_goal', contextGoal.trim());
      if (selectedDatasetId) fd.append('dataset_id', selectedDatasetId);
      if (mlTaskType) fd.append('ml_task_type', mlTaskType);
      if (mlTargetColumn && mlTaskType !== 'clustering') {
        fd.append('ml_target_column', mlTargetColumn);
      }
      if (!mlTaskType && selectedModelId) {
        fd.append('model_id', selectedModelId);
      }
      if (textInput.trim()) fd.append('text_input', textInput.trim());
      if (textFile) fd.append('text_file', textFile);
      if (imageFile) fd.append('image_file', imageFile);
      if (videoFile) fd.append('video_file', videoFile);
      fd.append('run_cv_detection', String(runDetection));
      fd.append('run_cv_segmentation', String(runSegmentation));
      fd.append('genai_provider', genaiProvider);
      fd.append('generate_ai_narrative', 'true');

      const res = await api.runMultimodalAnalysis(fd);
      setMultimodalResult(res);
      if (res.results?.decision_support) {
        setDecisionReport(res.results.decision_support);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const cols = previewData?.column_names || [];
  const res = multimodalResult;

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="multimodal"
        icon={Layers}
        badge="Unified Multimodal Orchestrator"
        title="Multimodal Hub — Combine Everything Together"
        description="Analyze spreadsheets, written text, images, and short videos together in one guided workflow to receive a single unified report."
        example="Pick a sales spreadsheet and paste customer reviews together to see data trends, sentiment checks, predictions, and recommendations side by side."
        helpText="Include all modalities or only the ones you have right now—unused modalities are safely skipped and reported."
        guide={{
          what: 'A central orchestrator connecting all 6 AI modules in one pipeline.',
          why: 'Real problems span spreadsheets, customer feedback, and photos together.',
          input: 'Any combination of dataset, text/document, image, or video.',
          process: 'Runs each available modality independently and fuses findings.',
          result: 'Shows executed vs. skipped steps, risk level, and a downloadable report.',
        }}
      />

      {/* Available Modalities Overview Grid */}
      <section className="space-y-3.5">
        <h2 className="text-[17px] sm:text-[18px] font-semibold text-slate-900">
          Available Modalities in This Workspace
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {MODALITY_OVERVIEW.map((mod) => {
            const Icon = mod.icon;
            const theme = getModuleTheme(mod.id);
            return (
              <div
                key={mod.id}
                className={`bg-white border ${theme.border} ${theme.topBar} rounded-xl shadow-sm p-4 flex flex-col justify-between gap-3`}
              >
                <div className="space-y-2">
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`h-8 w-8 rounded-lg ${theme.iconBg} border ${theme.border} flex items-center justify-center shrink-0`}
                    >
                      <Icon className="w-4 h-4" />
                    </span>
                    <h3 className="text-[15px] font-semibold text-slate-900">{mod.title}</h3>
                  </div>
                  <p className="text-[13.5px] text-slate-600 leading-[1.55]">{mod.does}</p>
                  <div className="text-[12.5px] space-y-0.5 text-slate-500">
                    <div>
                      <strong className="text-slate-700 font-medium">Input:</strong> {mod.input}
                    </div>
                    <div>
                      <strong className="text-slate-700 font-medium">Output:</strong> {mod.output}
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => focusElement(mod.targetInputId)}
                  className={`inline-flex items-center gap-1 text-[13px] font-semibold ${theme.textAccent} hover:underline w-fit`}
                >
                  Configure below
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      </section>

      <form onSubmit={handleRunMultimodal} className="space-y-5">
        <ModuleCard
          moduleId="multimodal"
          icon={Layers}
          title="Step 1: Select Your Information"
          subtitle="Include whichever pieces you want analyzed: spreadsheet, text/document, picture, or short video."
        >
          <div className="p-5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              <div>
                <label htmlFor="mm-dataset-select" className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Spreadsheet (Optional)
                </label>
                <select
                  id="mm-dataset-select"
                  value={selectedDatasetId}
                  onChange={(e) => setSelectedDatasetId(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900 focus:outline-none focus:border-[#2563EB]"
                >
                  <option value="">None (skip spreadsheet)</option>
                  {datasets.map((d) => (
                    <option key={d.dataset_id} value={d.dataset_id}>
                      {d.filename}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Upload Text Document (Optional — .txt, .md, .csv, .docx, .pdf)
                </label>
                <input
                  type="file"
                  accept=".txt,.md,.csv,.docx,.pdf"
                  onChange={(e) => setTextFile(e.target.files?.[0] || null)}
                  className="block w-full text-[13.5px] text-slate-600 bg-white border border-slate-200 rounded-lg px-3 py-1.5"
                />
              </div>
            </div>

            <div>
              <label htmlFor="mm-text-input" className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                Written Notes, Reviews, or News (Optional)
              </label>
              <textarea
                id="mm-text-input"
                rows={3}
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Paste customer comments, feedback, or market updates..."
                className="w-full bg-white border border-slate-200 rounded-lg p-3 text-[14px] text-slate-900 focus:outline-none focus:border-[#2563EB]"
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              <div>
                <label htmlFor="mm-image-input" className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Picture (Optional — .png, .jpg, .webp)
                </label>
                <input
                  id="mm-image-input"
                  type="file"
                  accept=".png,.jpg,.jpeg,.bmp,.webp"
                  onChange={(e) => setImageFile(e.target.files?.[0] || null)}
                  className="block w-full text-[13.5px] text-slate-600 bg-white border border-slate-200 rounded-lg px-3 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Short Video Clip (Optional — .mp4, .avi, .mov)
                </label>
                <input
                  type="file"
                  accept=".mp4,.avi,.mov,.webm"
                  onChange={(e) => setVideoFile(e.target.files?.[0] || null)}
                  className="block w-full text-[13.5px] text-slate-600 bg-white border border-slate-200 rounded-lg px-3 py-1.5"
                />
              </div>
            </div>
          </div>
        </ModuleCard>

        <ModuleCard
          moduleId="multimodal"
          icon={Play}
          title="Step 2 & 3: Choose Focus Area & Run Combined Analysis"
          subtitle="Pick a preset business/financial scenario or customize your question."
        >
          <div className="p-5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Preset Focus Area
                </label>
                <select
                  value={scenario}
                  onChange={(e) => handleScenarioChange(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900"
                >
                  <option value="business_intelligence">Business &amp; Customer Insights</option>
                  <option value="financial_analysis">Financial &amp; Market Insights</option>
                  <option value="general">General Analysis</option>
                </select>
              </div>
              <div>
                <label htmlFor="mm-goal-input" className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Your Question or Goal
                </label>
                <input
                  id="mm-goal-input"
                  type="text"
                  value={contextGoal}
                  onChange={(e) => setContextGoal(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900"
                />
              </div>
            </div>

            <div id="mm-ml-section">
              <AdvancedSection title="Advanced Settings (Optional ML prediction task, vision & AI writer)">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[13.5px]">
                  <div>
                    <label className="block font-medium text-slate-800 mb-1">
                      Prediction Task on Spreadsheet
                    </label>
                    <select
                      value={mlTaskType}
                      onChange={(e) => setMlTaskType(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                    >
                      <option value="">
                        Use active model ({models.length > 0 ? 'if selected' : 'none saved'})
                      </option>
                      <option value="classification">Train Category Predictor</option>
                      <option value="regression">Train Number Predictor</option>
                      <option value="clustering">Group Similar Rows</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-medium text-slate-800 mb-1">
                      Column to Predict
                    </label>
                    <select
                      value={mlTargetColumn}
                      disabled={!mlTaskType || mlTaskType === 'clustering'}
                      onChange={(e) => setMlTargetColumn(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900 disabled:bg-slate-100"
                    >
                      <option value="">Choose column</option>
                      {cols.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-4 text-[13.5px] text-slate-800 pt-1">
                  <label className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={runDetection}
                      onChange={(e) => setRunDetection(e.target.checked)}
                    />
                    Find objects in uploaded images/videos
                  </label>
                  <label className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={runSegmentation}
                      onChange={(e) => setRunSegmentation(e.target.checked)}
                    />
                    Highlight image background regions
                  </label>
                  <label className="inline-flex items-center gap-1.5">
                    <span>AI Writer:</span>
                    <select
                      value={genaiProvider}
                      onChange={(e) => setGenaiProvider(e.target.value)}
                      className="bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-[13.5px]"
                    >
                      <option value="auto">Auto (Best Configured Key)</option>
                      <option value="gemini">Google Gemini</option>
                      <option value="groq">Groq Cloud</option>
                      <option value="openrouter">OpenRouter</option>
                      <option value="ollama">Ollama (Local)</option>
                      <option value="openai">OpenAI</option>
                      <option value="huggingface">Hugging Face</option>
                    </select>
                  </label>
                </div>
              </AdvancedSection>
            </div>

            <ErrorBanner message={error} />

            <button
              id="mm-run-btn"
              type="submit"
              disabled={running}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {running ? 'Running Combined Analysis...' : 'Run Combined Analysis'}
            </button>
          </div>
        </ModuleCard>
      </form>

      {!res && (
        <EmptyHint
          title="Step 4: Your combined results will appear here"
          description="Click Run Combined Analysis above to see patterns, text findings, image detections, and practical recommendations in one place."
        />
      )}

      {res && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[17px] sm:text-[18px] font-semibold text-slate-900">
              Step 4: Unified Multimodal Results
            </h2>
            {res.results?.decision_support?.markdown_report && (
              <button
                type="button"
                onClick={() =>
                  downloadTextFile(
                    'multimodal_report.md',
                    res.results.decision_support.markdown_report,
                    'text/markdown;charset=utf-8'
                  )
                }
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13.5px] font-medium text-slate-800 shadow-sm"
              >
                <Download className="w-4 h-4 text-[#2563EB]" />
                Download Combined Report (.md)
              </button>
            )}
          </div>

          <PlainSummaryBox moduleId="multimodal" title="Executed & Skipped Modalities">
            <div className="flex flex-wrap gap-2 pt-1">
              {res.executed_modalities.map((mod) => (
                <span
                  key={mod}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-green-50 border border-green-200 text-green-800 font-medium"
                >
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#16A34A]" />
                  {formatLabel(mod)} completed
                </span>
              ))}
              {res.skipped_modalities.map((sk, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-slate-200 text-slate-600"
                >
                  <SkipForward className="w-3.5 h-3.5 text-slate-400" />
                  {formatLabel(sk.module)} skipped: {sk.reason}
                </span>
              ))}
            </div>
          </PlainSummaryBox>

          {res.results.decision_support && (
            <ModuleCard
              moduleId="decision-support"
              icon={ShieldCheck}
              title="Key Suggestions & Risk Level"
              action={
                <span className="text-xs text-slate-700">
                  Risk: <strong className="uppercase">{res.results.decision_support.overall_risk_level}</strong>
                  {res.results.decision_support.confidence_score !== null &&
                    ` • Certainty: ${Math.round(res.results.decision_support.confidence_score * 100)}%`}
                </span>
              }
            >
              <div className="divide-y divide-slate-100">
                {res.results.decision_support.recommendations.map((rec) => (
                  <div key={rec.id} className="p-4 space-y-1 text-xs">
                    <div className="font-semibold text-slate-900">{rec.title}</div>
                    <p className="text-slate-600">{rec.action}</p>
                  </div>
                ))}
              </div>
            </ModuleCard>
          )}

          {res.results.generative_ai?.response && (
            <ModuleCard
              moduleId="genai"
              icon={Bot}
              title="AI Cross-Modal Explanation"
              action={
                <span className="text-xs font-medium text-[#7C3AED]">
                  {res.results.generative_ai.provider_status?.provider}
                </span>
              }
            >
              <div className="p-5">
                <MarkdownRenderer content={res.results.generative_ai.response} />
              </div>
            </ModuleCard>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {res.results.data_science && (
              <ModuleCard moduleId="data-science" icon={BarChart3} title="Spreadsheet Highlights">
                <div className="p-5 text-xs">
                  <ul className="list-disc pl-5 space-y-1 text-slate-600">
                    {(res.results.data_science.analytical_summary?.key_findings || []).map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>
              </ModuleCard>
            )}

            {res.results.machine_learning?.model_info && (
              <ModuleCard
                moduleId="machine-learning"
                icon={Brain}
                title={`Prediction Check (${formatLabel(res.results.machine_learning.model_info.algorithm)})`}
              >
                <div className="p-5 text-xs">
                  <ul className="list-disc pl-5 space-y-1 text-slate-600">
                    {Object.entries(res.results.machine_learning.model_info.metrics || {})
                      .filter(([, v]) => typeof v === 'number')
                      .map(([k, v]) => (
                        <li key={k}>
                          <strong className="text-slate-900">
                            {formatLabel(k)} ({formatMetricValue(v)}):
                          </strong>{' '}
                          {describeMetricPlainly(k, v) || 'Measured on test rows.'}
                        </li>
                      ))}
                  </ul>
                </div>
              </ModuleCard>
            )}

            {res.results.nlp && (
              <ModuleCard moduleId="nlp" icon={MessageSquareText} title="Written Text Findings">
                <div className="p-5 space-y-2 text-xs">
                  <div>
                    Overall tone: <strong>{res.results.nlp.sentiment?.label}</strong> (
                    {Math.round((res.results.nlp.sentiment?.confidence || 0) * 100)}% confidence) •
                    Topic: <strong>{res.results.nlp.classification?.predicted_category}</strong>
                  </div>
                  <p className="text-slate-600">{res.results.nlp.summarization?.summary}</p>
                </div>
              </ModuleCard>
            )}

            {res.results.computer_vision && (
              <ModuleCard moduleId="vision" icon={Eye} title="Picture / Video Findings">
                <div className="p-5 space-y-2.5 text-[14px]">
                  {res.results.computer_vision.plant_disease?.status === 'completed' ? (
                    <div>
                      Plant Disease:{' '}
                      <strong>
                        {res.results.computer_vision.plant_disease.plant_species} —{' '}
                        {res.results.computer_vision.plant_disease.disease_name}
                      </strong>{' '}
                      ({Math.round((res.results.computer_vision.plant_disease.confidence || 0) * 100)}
                      % confidence)
                    </div>
                  ) : (
                    res.results.computer_vision.classification?.predictions?.[0] && (
                      <div>
                        Recognized:{' '}
                        <strong>
                          {res.results.computer_vision.classification.predictions[0].label}
                        </strong>{' '}
                        (
                        {Math.round(
                          res.results.computer_vision.classification.predictions[0].confidence * 100
                        )}
                        % certainty)
                      </div>
                    )
                  )}
                  {res.results.computer_vision.object_detection?.annotated_image_base64_png && (
                    <img
                      src={`data:image/png;base64,${res.results.computer_vision.object_detection.annotated_image_base64_png}`}
                      alt="Objects detected in uploaded image"
                      className="max-h-48 rounded-lg border border-slate-200"
                    />
                  )}
                </div>
              </ModuleCard>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
