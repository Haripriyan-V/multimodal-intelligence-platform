import React, { useRef, useState } from 'react';
import { Download, FileText, Loader2, MessageSquareText, Play, Upload } from 'lucide-react';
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

const ENTITY_PLAIN_LABEL = {
  PERSON: 'Person',
  ORG: 'Organization',
  GPE: 'Location',
  LOC: 'Place',
  DATE: 'Date',
  MONEY: 'Money / Amount',
  PERCENT: 'Percentage',
  TIME: 'Time',
  ENTITY: 'Key Entity',
};

export default function NlpPage() {
  const { nlpResult, setNlpResult } = usePlatform();
  const fileInputRef = useRef(null);

  const [text, setText] = useState(
    'Acme Corporation reported an 18% revenue surge to $4.5 million in New York on January 15, 2025. ' +
      'CEO Jane Doe highlighted strong cloud adoption and reliable customer retention. ' +
      'However, supply chain delays in Chicago increased quarterly logistics expenses by 7%.'
  );
  const [task, setTask] = useState('full');
  const [categories, setCategories] = useState(
    'Finance & Markets, Business & Sales, Technology & AI, Customer Feedback & Support, Operations & Logistics'
  );
  const [question, setQuestion] = useState('Where did supply chain delays occur?');
  const [maxSentences, setMaxSentences] = useState(2);
  const [useTransformer, setUseTransformer] = useState(true);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const result = nlpResult;

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      let res;
      if (uploadedFile) {
        const fd = new FormData();
        fd.append('file', uploadedFile);
        fd.append('task', task);
        fd.append('categories', categories);
        if (question.trim()) fd.append('question', question.trim());
        fd.append('max_sentences', String(maxSentences));
        fd.append('use_transformer', String(useTransformer));
        res = await api.uploadAnalyzeNlp(fd);
      } else {
        const catList = categories
          .split(',')
          .map((c) => c.trim())
          .filter(Boolean);
        res = await api.runNlpTask({
          text,
          task,
          max_sentences: Number(maxSentences),
          categories: catList.length >= 2 ? catList : null,
          question: question.trim() || null,
          use_transformer: useTransformer,
        });
      }
      setNlpResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadTextReport = () => {
    if (!result) return;
    const lines = ['Text Analysis Summary', '=====================', ''];
    if (result.sentiment) {
      lines.push(
        `Overall Opinion: ${result.sentiment.label} (confidence ${Math.round(
          (result.sentiment.confidence || 0) * 100
        )}%)`
      );
    }
    if (result.classification) {
      lines.push(`Main Topic: ${result.classification.predicted_category}`);
    }
    if (result.summarization?.summary) {
      lines.push('', 'Short Summary:', result.summarization.summary);
    }
    if (result.qa?.answer) {
      lines.push('', `Question: ${result.qa.question}`, `Answer: ${result.qa.answer}`);
    }
    if (result.ner?.entities?.length > 0) {
      lines.push(
        '',
        'Names, Places & Important Terms:',
        ...result.ner.entities.map((e) => `- ${e.text} (${ENTITY_PLAIN_LABEL[e.label] || e.label})`)
      );
    }
    downloadTextFile('text_analysis_summary.txt', lines.join('\n'));
  };

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="nlp"
        icon={MessageSquareText}
        badge="Natural Language Processing"
        title="Understand Text (Natural Language Processing)"
        description="Analyze customer reviews, articles, emails, or uploaded documents for sentiment, key names and dates, summaries, topics, and answers."
        example="Sentiment analysis checks whether feedback sounds positive, negative, or neutral; entity extraction highlights companies, people, money, and dates."
        helpText="Paste text below or upload a .txt, .md, .csv, .docx, or .pdf document."
        guide={{
          what: 'A complete text understanding toolkit using spaCy, NLTK, TF-IDF, and DistilBERT.',
          why: 'Turns unstructured reviews, reports, and feedback into structured insights.',
          input: 'Paste any text or upload a .txt, .md, .csv, .docx, or .pdf file.',
          process: 'Runs decimal-safe sentence splitting, NER, sentiment, summary, and classification.',
          result: 'Inspect tone bars, extracted entities, keyword chips, summary, and topic scores.',
        }}
      />

      <form onSubmit={handleAnalyze}>
        <ModuleCard
          moduleId="nlp"
          icon={MessageSquareText}
          title="Step 1: Add Written Text or Upload a Document"
          subtitle="Choose what NLP checks to run or run all checks together."
          action={
            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,.md,.csv,.docx,.pdf"
                onChange={(e) => setUploadedFile(e.target.files?.[0] || null)}
                className="hidden"
                id="nlp-file-upload"
              />
              <label
                htmlFor="nlp-file-upload"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-pink-200 bg-white hover:bg-pink-50 text-[13px] font-medium text-slate-800 cursor-pointer"
              >
                <Upload className="w-4 h-4 text-[#DB2777]" />
                {uploadedFile ? uploadedFile.name : 'Upload Document (.txt, .docx, .pdf)'}
              </label>
              {uploadedFile && (
                <button
                  type="button"
                  onClick={() => {
                    setUploadedFile(null);
                    if (fileInputRef.current) fileInputRef.current.value = '';
                  }}
                  className="text-[13px] text-red-600 hover:underline font-medium"
                >
                  Clear
                </button>
              )}
            </div>
          }
        >
          <div className="p-5 space-y-4">
            {!uploadedFile && (
              <div>
                <label htmlFor="nlp-text-input" className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Paste text to analyze
                </label>
                <textarea
                  id="nlp-text-input"
                  rows={4}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg p-3.5 text-[14px] text-slate-900 leading-[1.6] focus:outline-none focus:border-[#DB2777]"
                  placeholder="Paste customer reviews, articles, news stories, or meeting notes..."
                />
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              <div>
                <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                  Analysis Mode
                </label>
                <select
                  value={task}
                  onChange={(e) => setTask(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900"
                >
                  <option value="full">Run All NLP Checks (Recommended)</option>
                  <option value="sentiment">Sentiment Analysis (Positive / Negative / Neutral)</option>
                  <option value="ner">Named Entity Recognition (People, Orgs, Places, Dates)</option>
                  <option value="summarize">Text Summarization</option>
                  <option value="classify">Text Classification (Topic Categories)</option>
                  <option value="qa">Question Answering From Text</option>
                  <option value="preprocess">Keyword Extraction &amp; Text Preprocessing</option>
                </select>
              </div>

              {(task === 'full' || task === 'qa') && (
                <div>
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Ask a question about this text (optional)
                  </label>
                  <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="e.g., Where did delays occur?"
                    className="w-full bg-white border border-slate-200 rounded-lg px-3.5 py-2 text-[14px] text-slate-900"
                  />
                </div>
              )}
            </div>

            <AdvancedSection title="Advanced Settings (Topics list, summary length & transformer model)">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5 text-[13.5px]">
                <div>
                  <label className="block font-medium text-slate-800 mb-1.5">
                    Topic Categories (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={categories}
                    onChange={(e) => setCategories(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-800 mb-1.5">
                    Summary Length (sentences)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={maxSentences}
                    onChange={(e) => setMaxSentences(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                  />
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-[13.5px] text-slate-800">
                <input
                  type="checkbox"
                  checked={useTransformer}
                  onChange={(e) => setUseTransformer(e.target.checked)}
                />
                Use deep-learning language model when locally cached (DistilBERT with safe fallback)
              </label>
            </AdvancedSection>

            <ErrorBanner message={error} />

            <button
              type="submit"
              disabled={loading || (!uploadedFile && !text.trim())}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#DB2777] hover:bg-pink-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {loading ? 'Analyzing Text...' : 'Analyze Text'}
            </button>
          </div>
        </ModuleCard>
      </form>

      {result && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[17px] sm:text-[18px] font-semibold text-slate-900">Text Analysis Results</h2>
            <button
              type="button"
              onClick={handleDownloadTextReport}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13.5px] font-medium text-slate-800 shadow-sm"
            >
              <Download className="w-4 h-4 text-[#DB2777]" />
              Download Summary (.txt)
            </button>
          </div>

          <PlainSummaryBox moduleId="nlp" title="What AI Found in This Text">
            <p>
              {result.sentiment
                ? `Overall tone appears ${result.sentiment.label} (${Math.round(
                    (result.sentiment.confidence || 0) * 100
                  )}% confidence). `
                : ''}
              {result.classification
                ? `Best matching topic: "${result.classification.predicted_category}". `
                : ''}
              {result.ner ? `Detected ${result.ner.total_entities} named entity item(s).` : ''}
            </p>
          </PlainSummaryBox>

          {result.extracted_text_preview && (
            <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-4 text-xs space-y-1">
              <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-[#DB2777]" />
                Uploaded Document Preview ({result.source_filename})
              </div>
              <p className="text-slate-600 whitespace-pre-wrap">{result.extracted_text_preview}</p>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {result.sentiment && (
              <ModuleCard moduleId="nlp" icon={MessageSquareText} title="Sentiment Analysis">
                <div className="p-5 space-y-3">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="px-3 py-1 rounded-full bg-pink-50 border border-pink-200 text-xs font-bold uppercase text-[#BE185D]">
                      {result.sentiment.label}
                    </span>
                    <span className="text-xs text-slate-800">
                      Confidence: <strong>{Math.round((result.sentiment.confidence || 0) * 100)}%</strong>
                    </span>
                  </div>

                  {result.sentiment.distribution && (
                    <div className="space-y-1.5 pt-1">
                      <div className="text-xs font-medium text-slate-800">
                        Sentence-Level Tone Breakdown
                      </div>
                      {Object.entries(result.sentiment.distribution).map(([lbl, stats]) => (
                        <div key={lbl} className="space-y-0.5 text-xs">
                          <div className="flex justify-between">
                            <span className="capitalize text-slate-800">{lbl}</span>
                            <span className="font-mono text-slate-500">
                              {stats.count} ({stats.percentage}%)
                            </span>
                          </div>
                          <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full ${
                                lbl === 'positive'
                                  ? 'bg-[#16A34A]'
                                  : lbl === 'negative'
                                    ? 'bg-red-600'
                                    : 'bg-slate-400'
                              }`}
                              style={{ width: `${stats.percentage}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </ModuleCard>
            )}

            {result.preprocessing && (
              <ModuleCard moduleId="nlp" icon={MessageSquareText} title="Keyword Extraction & Text Stats">
                <div className="p-5 space-y-3 text-xs">
                  <div className="grid grid-cols-3 gap-2">
                    <div className="p-2.5 rounded-lg bg-[#F4F6FA] border border-slate-200">
                      <div className="text-slate-500">Sentences</div>
                      <div className="text-base font-bold text-slate-900">
                        {result.preprocessing.sentence_count}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-[#F4F6FA] border border-slate-200">
                      <div className="text-slate-500">Tokens</div>
                      <div className="text-base font-bold text-slate-900">
                        {result.preprocessing.token_count}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-[#F4F6FA] border border-slate-200">
                      <div className="text-slate-500">Unique Terms</div>
                      <div className="text-base font-bold text-slate-900">
                        {result.preprocessing.unique_token_count}
                      </div>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {result.preprocessing.top_keywords.map((kw) => (
                      <span
                        key={kw.keyword}
                        className="px-2.5 py-0.5 rounded-full bg-pink-50 border border-pink-200 text-[#BE185D] font-medium"
                      >
                        {kw.keyword} ({kw.count})
                      </span>
                    ))}
                  </div>
                </div>
              </ModuleCard>
            )}
          </div>

          {result.ner && (
            <ModuleCard
              moduleId="nlp"
              icon={FileText}
              title="Named Entity Recognition (People, Organizations, Places & Dates)"
              action={<span className="text-xs text-slate-600">{result.ner.total_entities} found</span>}
            >
              <div className="p-5">
                {result.ner.entities.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {result.ner.entities.map((ent, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#F4F6FA] border border-slate-200 text-xs"
                      >
                        <span className="font-semibold text-slate-900">{ent.text}</span>
                        <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-pink-50 text-[#BE185D] border border-pink-200">
                          {ENTITY_PLAIN_LABEL[ent.label] || ent.label}
                        </span>
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">No specific entities detected.</p>
                )}
              </div>
            </ModuleCard>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {result.summarization && (
              <ModuleCard moduleId="nlp" icon={FileText} title="Text Summarization">
                <div className="p-5 text-[14px]">
                  <p className="text-slate-800 leading-[1.6]">{result.summarization.summary}</p>
                </div>
              </ModuleCard>
            )}

            {result.classification && (
              <ModuleCard moduleId="nlp" icon={MessageSquareText} title="Text Classification">
                <div className="p-5 space-y-2.5 text-[13.5px]">
                  <div>
                    Predicted Topic:{' '}
                    <strong className="text-[#DB2777] font-semibold">
                      {result.classification.predicted_category}
                    </strong>
                  </div>
                  {result.classification.scores.map((s) => (
                    <div key={s.category} className="space-y-1">
                      <div className="flex justify-between">
                        <span>{s.category}</span>
                        <span className="font-mono text-slate-500">
                          {Math.round(s.score * 100)}%
                        </span>
                      </div>
                      <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[#DB2777] rounded-full"
                          style={{ width: `${Math.round(s.score * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </ModuleCard>
            )}
          </div>

          {result.qa && (
            <ModuleCard moduleId="nlp" icon={MessageSquareText} title="Question Answering From Text">
              <div className="p-5 space-y-2.5 text-[14px]">
                <div>
                  <span className="text-slate-500">Question: </span>
                  <strong className="text-slate-900 font-semibold">{result.qa.question}</strong>
                </div>
                <div className="p-3.5 rounded-lg bg-pink-50/70 border border-pink-200 text-slate-900 leading-[1.6]">
                  <strong>Answer:</strong> {result.qa.answer}
                </div>
              </div>
            </ModuleCard>
          )}

          <AdvancedSection title="Technical Details (Models executed, stems & lemmas)">
            <div className="space-y-2 text-xs text-slate-600">
              {result.sentiment && (
                <div>
                  Sentiment engine: <span className="font-mono">{result.sentiment.method}</span>
                  {result.sentiment.fallback_reason ? ` (${result.sentiment.fallback_reason})` : ''}
                </div>
              )}
              {result.ner && (
                <div>
                  NER engine: <span className="font-mono">{result.ner.model}</span>
                  {result.ner.fallback_reason ? ` (${result.ner.fallback_reason})` : ''}
                </div>
              )}
              {result.preprocessing?.stemmed_sample?.length > 0 && (
                <div>
                  Sample stems:{' '}
                  <span className="font-mono">
                    {result.preprocessing.stemmed_sample.slice(0, 10).join(', ')}
                  </span>
                </div>
              )}
              {result.preprocessing?.lemmatized_sample?.length > 0 && (
                <div>
                  Sample lemmas:{' '}
                  <span className="font-mono">
                    {result.preprocessing.lemmatized_sample.slice(0, 10).join(', ')}
                  </span>
                </div>
              )}
            </div>
          </AdvancedSection>
        </div>
      )}
    </div>
  );
}
