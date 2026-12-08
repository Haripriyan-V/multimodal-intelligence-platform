import React, { useState } from 'react';
import { MessageSquareText, Play } from 'lucide-react';
import { api } from '../services/api';

export default function NlpPage() {
  const [text, setText] = useState(
    'The predictive churn pipeline is accurate and helpful, though missing values caused a slight delay in reporting.'
  );
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.analyzeTextNlp({ text, top_k_keywords: 8 });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Natural Language Processing (NLP)</h2>
        <p className="text-xs text-slate-400 mt-1">
          Deterministic text normalization, tokenization, keyword extraction, and baseline lexicon sentiment analysis.
        </p>
      </div>

      <form onSubmit={handleAnalyze} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <label className="block text-xs font-medium text-slate-300">Input Text</label>
        <textarea
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-sm text-slate-200"
          placeholder="Paste text feedback, reviews, or operational notes..."
        />
        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">{error}</div>
        )}
        <button
          type="submit"
          disabled={loading || !text.trim()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white disabled:opacity-50"
        >
          <Play className="w-3.5 h-3.5" />
          {loading ? 'Analyzing...' : 'Analyze Text'}
        </button>
      </form>

      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <MessageSquareText className="w-4 h-4 text-sky-400" />
              Preprocessing & Top Keywords
            </h3>
            <div className="grid grid-cols-3 gap-2 text-xs">
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Sentences</div>
                <div className="text-base font-bold text-white">{result.preprocessing.sentence_count}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Tokens</div>
                <div className="text-base font-bold text-white">{result.preprocessing.token_count}</div>
              </div>
              <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Unique</div>
                <div className="text-base font-bold text-white">{result.preprocessing.unique_token_count}</div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {result.preprocessing.top_keywords.map((kw) => (
                <span key={kw.keyword} className="px-2.5 py-1 rounded-full bg-slate-800 text-xs text-slate-200">
                  {kw.keyword} ({kw.count})
                </span>
              ))}
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">Baseline Sentiment Output</h3>
            <div className="flex items-center gap-4">
              <span className="px-3 py-1 rounded-full bg-slate-800 text-sm font-semibold uppercase text-sky-300">
                {result.sentiment.label}
              </span>
              <span className="text-xs text-slate-300 font-mono">
                Polarity: {result.sentiment.polarity_score} ({result.sentiment.method})
              </span>
            </div>
            <ul className="list-disc pl-5 text-xs text-slate-400 space-y-1">
              {result.sentiment.limitations.map((lim, i) => (
                <li key={i}>{lim}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
