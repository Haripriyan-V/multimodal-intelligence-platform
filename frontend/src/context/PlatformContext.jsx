import React, { createContext, useCallback, useEffect, useState } from 'react';
import { api } from '../services/api';

export const PlatformContext = createContext(null);

export function PlatformProvider({ children }) {
  const [backendHealth, setBackendHealth] = useState({ status: 'checking' });
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [previewData, setPreviewData] = useState(null);
  const [edaResult, setEdaResult] = useState(null);
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState('');
  const [latestPrediction, setLatestPrediction] = useState(null);
  const [decisionReport, setDecisionReport] = useState(null);
  const [globalError, setGlobalError] = useState('');

  const refreshHealth = useCallback(async () => {
    try {
      const res = await api.checkHealth();
      setBackendHealth(res);
    } catch (err) {
      setBackendHealth({ status: 'offline', error: err.message });
    }
  }, []);

  const refreshDatasets = useCallback(async () => {
    try {
      const res = await api.listDatasets();
      setDatasets(res.datasets || []);
      setSelectedDatasetId((prev) => {
        if (prev && res.datasets?.some((d) => d.dataset_id === prev)) return prev;
        return res.datasets?.[0]?.dataset_id || '';
      });
    } catch (err) {
      setGlobalError(err.message);
    }
  }, []);

  const refreshModels = useCallback(async () => {
    try {
      const res = await api.listModels();
      setModels(res.models || []);
      setSelectedModelId((prev) => {
        if (prev && res.models?.some((m) => m.model_id === prev)) return prev;
        return res.models?.[0]?.model_id || '';
      });
    } catch (err) {
      setGlobalError(err.message);
    }
  }, []);

  const loadPreview = useCallback(async (datasetId) => {
    if (!datasetId) {
      setPreviewData(null);
      return;
    }
    try {
      const res = await api.previewDataset(datasetId, 15);
      setPreviewData(res);
    } catch (err) {
      setGlobalError(err.message);
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    refreshDatasets();
    refreshModels();
  }, [refreshHealth, refreshDatasets, refreshModels]);

  useEffect(() => {
    if (selectedDatasetId) {
      loadPreview(selectedDatasetId);
    }
  }, [selectedDatasetId, loadPreview]);

  const value = {
    backendHealth,
    datasets,
    selectedDatasetId,
    setSelectedDatasetId,
    previewData,
    setPreviewData,
    edaResult,
    setEdaResult,
    models,
    selectedModelId,
    setSelectedModelId,
    latestPrediction,
    setLatestPrediction,
    decisionReport,
    setDecisionReport,
    globalError,
    setGlobalError,
    refreshHealth,
    refreshDatasets,
    refreshModels,
    loadPreview,
  };

  return <PlatformContext.Provider value={value}>{children}</PlatformContext.Provider>;
}
