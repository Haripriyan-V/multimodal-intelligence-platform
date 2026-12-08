import React, { useEffect, useState } from 'react';
import { Brain, Play, Send } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { formatLabel, formatMetricValue, parseTypedValue } from '../utils/formatters';

export default function MachineLearningPage() {
  const {
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    previewData,
    models,
    selectedModelId,
    setSelectedModelId,
    setLatestPrediction,
    refreshModels,
  } = usePlatform();

  const [algorithmsMap, setAlgorithmsMap] = useState({
    classification: ['random_forest', 'logistic_regression', 'gradient_boosting', 'decision_tree'],
    regression: ['random_forest', 'linear_regression', 'ridge', 'gradient_boosting'],
    clustering: ['kmeans', 'agglomerative', 'dbscan'],
  });
  const [taskType, setTaskType] = useState('classification');
  const [algorithm, setAlgorithm] = useState('random_forest');
  const [targetColumn, setTargetColumn] = useState('');
  const [testSize, setTestSize] = useState(0.2);
  const [nClusters, setNClusters] = useState(3);
  const [training, setTraining] = useState(false);
  const [trainResult, setTrainResult] = useState(null);
  const [trainError, setTrainError] = useState('');

  const [formValues, setFormValues] = useState({});
  const [predicting, setPredicting] = useState(false);
  const [predictResult, setPredictResult] = useState(null);
  const [predictError, setPredictError] = useState('');

  useEffect(() => {
    api
      .getAlgorithms()
      .then((res) => setAlgorithmsMap(res))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const list = algorithmsMap[taskType] || [];
    if (list.length > 0 && !list.includes(algorithm)) {
      setAlgorithm(list[0]);
    }
  }, [taskType, algorithmsMap, algorithm]);

  useEffect(() => {
    const cols = previewData?.column_names || [];
    if (cols.length > 0 && (!targetColumn || !cols.includes(targetColumn))) {
      setTargetColumn(cols[cols.length - 1]);
    }
  }, [previewData, targetColumn]);

  const activeModel = models.find((m) => m.model_id === selectedModelId) || trainResult;

  useEffect(() => {
    if (!activeModel?.feature_columns) return;
    const sampleRow = previewData?.preview?.[0] || {};
    const next = {};
    activeModel.feature_columns.forEach((feat) => {
      next[feat] = sampleRow[feat] !== undefined && sampleRow[feat] !== null ? String(sampleRow[feat]) : '';
    });
    setFormValues(next);
  }, [activeModel?.model_id, previewData]);

  const handleTrain = async (e) => {
    e.preventDefault();
    if (!selectedDatasetId) return;
    setTrainError('');
    setTraining(true);
    try {
      const res = await api.trainModel({
        dataset_id: selectedDatasetId,
        task_type: taskType,
        algorithm,
        target_column: taskType === 'clustering' ? null : targetColumn,
        test_size: Number(testSize),
        n_clusters: Number(nClusters),
      });
      setTrainResult(res);
      await refreshModels();
      setSelectedModelId(res.model_id);
    } catch (err) {
      setTrainError(err.message);
    } finally {
      setTraining(false);
    }
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    if (!activeModel) return;
    setPredictError('');
    setPredicting(true);
    try {
      const numericSet = new Set(activeModel.feature_types?.numeric || []);
      const record = {};
      activeModel.feature_columns.forEach((feat) => {
        record[feat] = parseTypedValue(formValues[feat], numericSet.has(feat));
      });
      const res = await api.predictWithModel({
        model_id: activeModel.model_id,
        records: [record],
      });
      setPredictResult(res);
      setLatestPrediction({ ...res, input_records: [record] });
    } catch (err) {
      setPredictError(err.message);
    } finally {
      setPredicting(false);
    }
  };

  const columns = previewData?.column_names || [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Machine Learning Studio</h2>
        <p className="text-xs text-slate-400 mt-1">
          Train leakage-free Scikit-learn pipelines, evaluate holdout metrics, and run real-time predictions.
        </p>
      </div>

      <form
        onSubmit={handleTrain}
        className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4"
      >
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-400" />
          Model Training Configuration
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Dataset</label>
            <select
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              {datasets.map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.filename} ({d.category})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Task Type</label>
            <select
              value={taskType}
              onChange={(e) => setTaskType(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              <option value="classification">Classification</option>
              <option value="regression">Regression</option>
              <option value="clustering">Clustering</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Algorithm</label>
            <select
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            >
              {(algorithmsMap[taskType] || []).map((algo) => (
                <option key={algo} value={algo}>
                  {formatLabel(algo)}
                </option>
              ))}
            </select>
          </div>

          {taskType !== 'clustering' ? (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Target Column</label>
              <select
                value={targetColumn}
                onChange={(e) => setTargetColumn(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              >
                {columns.map((col) => (
                  <option key={col} value={col}>
                    {col}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Clusters (k)</label>
              <input
                type="number"
                min={2}
                max={12}
                value={nClusters}
                onChange={(e) => setNClusters(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              />
            </div>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1">Test Split ({testSize})</label>
            <input
              type="range"
              min="0.1"
              max="0.4"
              step="0.05"
              value={testSize}
              disabled={taskType === 'clustering'}
              onChange={(e) => setTestSize(e.target.value)}
              className="w-full mt-2"
            />
          </div>
        </div>

        {trainError && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">
            {trainError}
          </div>
        )}

        <button
          type="submit"
          disabled={!selectedDatasetId || training}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-xs font-medium text-white disabled:opacity-50"
        >
          <Play className="w-3.5 h-3.5" />
          {training ? 'Training Pipeline...' : 'Train & Evaluate Model'}
        </button>
      </form>

      {models.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-sm font-semibold text-white">Model Evaluation & Registry</h3>
            <select
              value={selectedModelId}
              onChange={(e) => setSelectedModelId(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
            >
              {models.map((m) => (
                <option key={m.model_id} value={m.model_id}>
                  {m.model_id} ({m.task_type} / {m.algorithm})
                </option>
              ))}
            </select>
          </div>

          {activeModel && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-3">
                <div className="text-xs text-slate-400">
                  Train Samples: <span className="text-white font-mono">{activeModel.train_samples}</span>{' '}
                  • Test Samples: <span className="text-white font-mono">{activeModel.test_samples}</span>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                  {Object.entries(activeModel.metrics || {})
                    .filter(([, val]) => typeof val === 'number' || val === null)
                    .map(([k, v]) => (
                      <div key={k} className="p-2.5 rounded bg-slate-900 border border-slate-800">
                        <div className="text-[10px] uppercase text-slate-400">{formatLabel(k)}</div>
                        <div className="text-base font-semibold text-white font-mono">
                          {formatMetricValue(v)}
                        </div>
                      </div>
                    ))}
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-2.5">
                <h4 className="text-xs font-semibold text-slate-300">Top Feature Importances</h4>
                {(activeModel.feature_importances || []).length > 0 ? (
                  <div className="space-y-2">
                    {activeModel.feature_importances.slice(0, 6).map((item) => {
                      const maxImp = activeModel.feature_importances[0]?.importance || 1;
                      const pct = Math.min(100, Math.round((item.importance / maxImp) * 100));
                      return (
                        <div key={item.feature} className="space-y-1">
                          <div className="flex justify-between text-xs">
                            <span className="font-mono text-slate-300 truncate pr-2">
                              {item.feature}
                            </span>
                            <span className="font-mono text-slate-400">{item.importance}</span>
                          </div>
                          <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-purple-500 rounded-full"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">
                    Feature importances are not exposed by this estimator.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {activeModel && activeModel.supports_out_of_sample_prediction && (
        <form
          onSubmit={handlePredict}
          className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4"
        >
          <h3 className="text-sm font-semibold text-white">Real-Time Prediction</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {activeModel.feature_columns.map((feat) => (
              <div key={feat}>
                <label className="block text-xs font-mono text-slate-400 mb-1">{feat}</label>
                <input
                  type="text"
                  required
                  value={formValues[feat] ?? ''}
                  onChange={(e) => setFormValues((prev) => ({ ...prev, [feat]: e.target.value }))}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
                />
              </div>
            ))}
          </div>

          {predictError && (
            <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">
              {predictError}
            </div>
          )}

          <button
            type="submit"
            disabled={predicting}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" />
            {predicting ? 'Predicting...' : 'Run Prediction'}
          </button>

          {predictResult && (
            <div className="p-4 rounded-lg bg-slate-950 border border-emerald-700/50 space-y-2">
              <div className="text-xs text-slate-400">
                Prediction Result ({predictResult.algorithm})
              </div>
              {predictResult.predictions.map((p) => (
                <div key={p.row_index} className="flex flex-wrap items-center gap-4 text-sm">
                  <span className="text-white font-semibold">
                    Output: <span className="text-emerald-400 font-mono">{String(p.prediction)}</span>
                  </span>
                  {p.confidence !== undefined && (
                    <span className="text-xs text-slate-300">
                      Confidence: <span className="font-mono text-sky-300">{p.confidence}</span>
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </form>
      )}
    </div>
  );
}
