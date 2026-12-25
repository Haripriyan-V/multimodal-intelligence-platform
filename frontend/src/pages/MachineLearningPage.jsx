import React, { useEffect, useState } from 'react';
import { BarChart3, Brain, Download, Loader2, Play, Send } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import {
  describeMetricPlainly,
  downloadTextFile,
  formatLabel,
  formatMetricValue,
  parseTypedValue,
} from '../utils/formatters';
import {
  AdvancedSection,
  EmptyHint,
  ErrorBanner,
  ModuleCard,
  PageIntro,
  PlainSummaryBox,
} from '../components/SimpleUi';

const GOAL_HELP = {
  classification:
    'Classification: Automatically place new information into the right category (e.g., whether a customer will stay or leave).',
  regression:
    'Regression: Estimate a numeric value from patterns (e.g., predicting a house price or monthly spend).',
  clustering:
    'Clustering: Automatically group similar rows together when there is no label column to predict.',
};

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
  const [taskHint, setTaskHint] = useState(null);
  const [testSize, setTestSize] = useState(0.2);
  const [nClusters, setNClusters] = useState(3);
  const [tuneHyperparams, setTuneHyperparams] = useState(false);
  const [training, setTraining] = useState(false);
  const [comparing, setComparing] = useState(false);
  const [trainResult, setTrainResult] = useState(null);
  const [comparisonResult, setComparisonResult] = useState(null);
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

  useEffect(() => {
    if (!selectedDatasetId || !targetColumn || taskType === 'clustering') {
      setTaskHint(null);
      return;
    }
    let cancelled = false;
    api
      .suggestMlTask(selectedDatasetId, targetColumn)
      .then((res) => {
        if (!cancelled) {
          setTaskHint(res);
          setTaskType(res.recommended_task);
        }
      })
      .catch(() => {
        if (!cancelled) setTaskHint(null);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedDatasetId, targetColumn]);

  const activeModel = models.find((m) => m.model_id === selectedModelId) || trainResult;

  useEffect(() => {
    if (!activeModel?.feature_columns) return;
    const sampleRow = previewData?.preview?.[0] || {};
    const next = {};
    activeModel.feature_columns.forEach((feat) => {
      next[feat] =
        sampleRow[feat] !== undefined && sampleRow[feat] !== null ? String(sampleRow[feat]) : '';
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
        tune_hyperparameters: tuneHyperparams,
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

  const handleCompare = async () => {
    if (!selectedDatasetId) return;
    setTrainError('');
    setComparing(true);
    try {
      const res = await api.compareModels({
        dataset_id: selectedDatasetId,
        task_type: taskType,
        target_column: taskType === 'clustering' ? null : targetColumn,
        test_size: Number(testSize),
        n_clusters: Number(nClusters),
        tune_hyperparameters: tuneHyperparams,
      });
      setComparisonResult(res);
      setTrainResult(res.best_model);
      await refreshModels();
      setSelectedModelId(res.best_model_id);
    } catch (err) {
      setTrainError(err.message);
    } finally {
      setComparing(false);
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

  const handleDownloadModelSummary = () => {
    if (!activeModel) return;
    const lines = [
      `Model Summary: ${activeModel.model_id}`,
      `Goal: ${activeModel.task_type}`,
      `Algorithm: ${formatLabel(activeModel.algorithm)}`,
      `Target Column: ${activeModel.target_column || 'None (Clustering)'}`,
      `Training Rows: ${activeModel.train_samples} | Test Rows: ${activeModel.test_samples}`,
      '',
      'Evaluation Metrics:',
      ...Object.entries(activeModel.metrics || {}).map(
        ([k, v]) =>
          `- ${formatLabel(k)}: ${formatMetricValue(v)}${
            describeMetricPlainly(k, v) ? ` (${describeMetricPlainly(k, v)})` : ''
          }`
      ),
    ];
    downloadTextFile(`${activeModel.model_id}_summary.txt`, lines.join('\n'));
  };

  const columns = previewData?.column_names || [];
  const activeMetricsList = activeModel
    ? Object.entries(activeModel.metrics || {}).filter(
        ([, val]) => typeof val === 'number' || val === null
      )
    : [];

  return (
    <div className="space-y-6">
      <PageIntro
        moduleId="machine-learning"
        icon={Brain}
        badge="Machine Learning Studio"
        title="Make Predictions (Machine Learning)"
        description="Teach a model from historical examples in your spreadsheet so it can classify new records, forecast numbers, or discover natural groups."
        example="Pick a customer spreadsheet, select 'churn' as the target column, and compare algorithms to see which predicts best."
        helpText="Choose a spreadsheet and prediction goal below."
        guide={{
          what: 'Automated Scikit-learn training, comparison, evaluation, and prediction.',
          why: 'Reveals which factors drive outcomes and estimates values for new inputs.',
          input: 'Any uploaded or sample spreadsheet plus the column you want to predict.',
          process: 'Splits train/test rows without leakage, fits pipelines, and computes real metrics.',
          result: 'View honest test scores, feature importance, charts, and try live predictions.',
        }}
      />

      {datasets.length === 0 ? (
        <EmptyHint
          title="No spreadsheet available yet"
          description="Go to Data Science first to upload a CSV or Excel spreadsheet before teaching a prediction model."
        />
      ) : (
        <form onSubmit={handleTrain}>
          <ModuleCard
            moduleId="machine-learning"
            icon={Brain}
            title="1. Model Training — Classification, Regression & Clustering"
            subtitle="Select your spreadsheet, prediction type, and target column."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
                <div>
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Spreadsheet to Learn From
                  </label>
                  <select
                    value={selectedDatasetId}
                    onChange={(e) => setSelectedDatasetId(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                  >
                    {datasets.map((d) => (
                      <option key={d.dataset_id} value={d.dataset_id}>
                        {d.filename}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                    Prediction Task
                  </label>
                  <select
                    value={taskType}
                    onChange={(e) => setTaskType(e.target.value)}
                    className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                  >
                    <option value="classification">Classification (Predict a Category)</option>
                    <option value="regression">Regression (Predict a Number)</option>
                    <option value="clustering">Clustering (Group Similar Rows)</option>
                  </select>
                </div>

                {taskType !== 'clustering' ? (
                  <div>
                    <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                      Column to Predict
                    </label>
                    <select
                      value={targetColumn}
                      onChange={(e) => setTargetColumn(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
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
                    <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">
                      Number of Groups
                    </label>
                    <input
                      type="number"
                      min={2}
                      max={12}
                      value={nClusters}
                      onChange={(e) => setNClusters(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                    />
                  </div>
                )}
              </div>

              <div className="text-[13.5px] text-slate-700 bg-purple-50/70 border border-purple-200 rounded-lg px-4 py-3 leading-[1.5]">
                <strong className="text-slate-900 font-semibold">Task Guide: </strong>
                {GOAL_HELP[taskType]}
                {taskHint && taskType !== 'clustering' && (
                  <span className="block mt-1 text-[#6D28D9] font-medium">
                    Suggested for <strong>{taskHint.target_column}</strong>: {taskHint.reason}
                  </span>
                )}
              </div>

              <AdvancedSection title="Advanced Training Options (Algorithm, test split & GridSearchCV tuning)">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5 text-[13.5px]">
                  <div>
                    <label className="block font-medium text-slate-800 mb-1.5">
                      Learning Algorithm
                    </label>
                    <select
                      value={algorithm}
                      onChange={(e) => setAlgorithm(e.target.value)}
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900"
                    >
                      {(algorithmsMap[taskType] || []).map((algo) => (
                        <option key={algo} value={algo}>
                          {formatLabel(algo)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block font-medium text-slate-800 mb-1.5">
                      Held-Out Check Portion ({Math.round(Number(testSize) * 100)}% test split)
                    </label>
                    <input
                      type="range"
                      min="0.1"
                      max="0.4"
                      step="0.05"
                      value={testSize}
                      disabled={taskType === 'clustering'}
                      onChange={(e) => setTestSize(e.target.value)}
                      className="w-full mt-2 accent-[#7C3AED]"
                    />
                  </div>

                  {taskType !== 'clustering' && (
                    <div className="flex items-center pt-5">
                      <label className="inline-flex items-center gap-2 text-slate-800 font-medium">
                        <input
                          type="checkbox"
                          checked={tuneHyperparams}
                          onChange={(e) => setTuneHyperparams(e.target.checked)}
                        />
                        Auto-tune hyperparameters (GridSearchCV)
                      </label>
                    </div>
                  )}
                </div>
              </AdvancedSection>

              <ErrorBanner message={trainError} />

              <div className="flex flex-wrap items-center gap-2.5">
                <button
                  type="submit"
                  disabled={!selectedDatasetId || training || comparing}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#7C3AED] hover:bg-purple-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
                >
                  {training ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                  {training ? 'Training Model...' : 'Train & Test Model'}
                </button>

                <button
                  type="button"
                  onClick={handleCompare}
                  disabled={!selectedDatasetId || training || comparing}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-purple-50/70 border border-purple-200 hover:bg-purple-100/70 text-[13.5px] font-semibold text-[#6D28D9] disabled:opacity-50"
                >
                  {comparing ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <BarChart3 className="w-4 h-4" />
                  )}
                  {comparing ? 'Comparing Methods...' : 'Compare All Algorithms'}
                </button>
              </div>
            </div>
          </ModuleCard>
        </form>
      )}

      {comparisonResult?.comparison?.length > 0 && (
        <ModuleCard
          moduleId="machine-learning"
          icon={BarChart3}
          title={`2. Model Comparison (${formatLabel(comparisonResult.task_type)})`}
          subtitle="Click any row to inspect that saved model below."
          action={
            <span className="text-xs font-semibold text-green-800 bg-green-50 border border-green-200 px-2.5 py-0.5 rounded-full">
              Best Performer: {formatLabel(comparisonResult.best_algorithm)}
            </span>
          }
        >
          <div className="overflow-x-auto">
            <table className="min-w-full text-[13.5px] text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-800 text-[12.5px]">
                <tr>
                  <th className="px-4 py-2.5 font-semibold">Rank</th>
                  <th className="px-4 py-2.5 font-semibold">Algorithm</th>
                  <th className="px-4 py-2.5 font-semibold">Evaluation Scores</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {comparisonResult.comparison.map((row) => (
                  <tr
                    key={row.model_id}
                    onClick={() => setSelectedModelId(row.model_id)}
                    className="hover:bg-purple-50/50 cursor-pointer"
                  >
                    <td className="px-4 py-2.5 font-semibold">#{row.rank}</td>
                    <td className="px-4 py-2.5 font-semibold text-[#7C3AED]">
                      {formatLabel(row.algorithm)}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {Object.entries(row.metrics || {})
                        .filter(([, v]) => typeof v === 'number')
                        .map(([k, v]) => `${formatLabel(k)}: ${formatMetricValue(v)}`)
                        .join(' • ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ModuleCard>
      )}

      {models.length > 0 && activeModel && (
        <ModuleCard
          moduleId="machine-learning"
          icon={BarChart3}
          title="3. Model Evaluation — Verified Test Performance"
          subtitle={`Trained on ${activeModel.train_samples} rows and evaluated on ${activeModel.test_samples} unseen rows.`}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={selectedModelId}
                onChange={(e) => setSelectedModelId(e.target.value)}
                aria-label="Select saved model"
                className="bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-[13.5px] text-slate-900"
              >
                {models.map((m) => (
                  <option key={m.model_id} value={m.model_id}>
                    {formatLabel(m.algorithm)} — {m.target_column || 'Groups'}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={handleDownloadModelSummary}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13px] font-medium text-slate-800"
              >
                <Download className="w-4 h-4 text-[#7C3AED]" />
                Save Summary
              </button>
            </div>
          }
        >
          <div className="p-5 space-y-5">
            <PlainSummaryBox
              moduleId="machine-learning"
              title="What These Evaluation Scores Mean"
              subtitle="Important: Metrics reflect performance on your held-out test rows, not guaranteed future outcomes."
            >
              <ul className="list-disc pl-5 space-y-1">
                {activeMetricsList.map(([k, v]) => {
                  const plain = describeMetricPlainly(k, v);
                  return (
                    <li key={k}>
                      <strong>
                        {formatLabel(k)} ({formatMetricValue(v)}):
                      </strong>{' '}
                      {plain || 'Measured on the held-out evaluation split.'}
                    </li>
                  );
                })}
              </ul>
            </PlainSummaryBox>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="border border-slate-200 rounded-xl p-4 space-y-2.5 bg-[#F4F6FA]/50">
                <h3 className="text-[15px] font-semibold text-slate-900">
                  Top Predictive Feature Drivers
                </h3>
                {(activeModel.feature_importances || []).length > 0 ? (
                  <div className="space-y-2">
                    {activeModel.feature_importances.slice(0, 6).map((item) => {
                      const maxImp = activeModel.feature_importances[0]?.importance || 1;
                      const pct = Math.min(100, Math.round((item.importance / maxImp) * 100));
                      return (
                        <div key={item.feature} className="space-y-1">
                          <div className="flex justify-between text-[13px]">
                            <span className="font-medium text-slate-800 truncate pr-2">
                              {item.feature}
                            </span>
                            <span className="font-mono text-slate-500">
                              {formatMetricValue(item.importance)}
                            </span>
                          </div>
                          <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-[#7C3AED] rounded-full"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-[13.5px] text-slate-500">
                    Feature importance rankings are not exposed for this algorithm.
                  </p>
                )}
              </div>

              {activeModel.performance_chart_base64 && (
                <div className="border border-slate-200 rounded-xl p-4 space-y-2 bg-white">
                  <h3 className="text-[15px] font-semibold text-slate-900">Visual Performance Chart</h3>
                  <img
                    src={`data:image/png;base64,${activeModel.performance_chart_base64}`}
                    alt="Model performance chart"
                    className="w-full h-auto rounded-lg border border-slate-200"
                  />
                </div>
              )}
            </div>

            <AdvancedSection title="Technical Details (Model ID, exact scores & hyperparameters)">
              <div className="text-xs text-slate-600 space-y-2">
                <div>
                  <strong>Model ID:</strong> <span className="font-mono">{activeModel.model_id}</span>
                </div>
                {activeModel.best_params && (
                  <div className="font-mono bg-[#F4F6FA] border border-slate-200 rounded-lg p-2.5">
                    Tuned Parameters: {JSON.stringify(activeModel.best_params)}
                  </div>
                )}
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                  {activeMetricsList.map(([k, v]) => (
                    <div key={k} className="p-2.5 rounded-lg bg-[#F4F6FA] border border-slate-200">
                      <div className="text-[11px] text-slate-500">{formatLabel(k)}</div>
                      <div className="text-sm font-semibold text-slate-900 font-mono mt-0.5">
                        {formatMetricValue(v)}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </AdvancedSection>
          </div>
        </ModuleCard>
      )}

      {activeModel && activeModel.supports_out_of_sample_prediction && (
        <form onSubmit={handlePredict}>
          <ModuleCard
            moduleId="machine-learning"
            icon={Send}
            title="4. Model Prediction — Test New Input Values"
            subtitle="Pre-filled with a sample row from your dataset; edit any field and click Predict Now."
          >
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {activeModel.feature_columns.map((feat) => (
                  <div key={feat}>
                    <label className="block text-[13.5px] font-medium text-slate-800 mb-1.5">{feat}</label>
                    <input
                      type="text"
                      required
                      value={formValues[feat] ?? ''}
                      onChange={(e) =>
                        setFormValues((prev) => ({ ...prev, [feat]: e.target.value }))
                      }
                      className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-[14px] text-slate-900 focus:outline-none focus:border-[#7C3AED]"
                    />
                  </div>
                ))}
              </div>

              <ErrorBanner message={predictError} />

              <button
                type="submit"
                disabled={predicting}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#7C3AED] hover:bg-purple-700 text-[13.5px] font-semibold text-white shadow-sm disabled:opacity-50"
              >
                {predicting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                {predicting ? 'Predicting...' : 'Predict Now'}
              </button>

              {predictResult && (
                <div className="p-4 rounded-xl bg-purple-50/70 border border-purple-200 space-y-2">
                  <div className="text-[13.5px] font-semibold text-[#6D28D9]">
                    Estimated Result ({formatLabel(predictResult.algorithm)})
                  </div>
                  {predictResult.predictions.map((p) => (
                    <div key={p.row_index} className="space-y-1 text-[14px]">
                      <div className="text-slate-900 font-semibold">
                        Predicted {activeModel.target_column || 'Cluster'}:{' '}
                        <span className="text-[#7C3AED] font-mono">{String(p.prediction)}</span>
                      </div>
                      {p.explanation && <div className="text-[13px] text-slate-600">{p.explanation}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </ModuleCard>
        </form>
      )}
    </div>
  );
}
