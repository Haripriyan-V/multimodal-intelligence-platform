import React, { createContext, useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../services/api';

export const PlatformContext = createContext(null);

const OFFLINE_RETRY_MS = 10000;
const HEALTHY_POLL_MS = 60000;

export function PlatformProvider({ children }) {
  const [backendHealth, setBackendHealth] = useState({ status: 'checking' });
  const [healthChecking, setHealthChecking] = useState(false);
  const [datasets, setDatasets] = useState([]);
  const [loadingDatasets, setLoadingDatasets] = useState(false);
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [previewData, setPreviewData] = useState(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [previewError, setPreviewError] = useState('');
  const [edaResult, setEdaResult] = useState(null);
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState('');
  const [latestPrediction, setLatestPrediction] = useState(null);
  const [nlpResult, setNlpResult] = useState(null);
  const [visionResult, setVisionResult] = useState(null);
  const [decisionReport, setDecisionReport] = useState(null);
  const [multimodalResult, setMultimodalResult] = useState(null);
  const [globalError, setGlobalError] = useState('');

  const lastStatusRef = useRef('checking');

  const refreshDatasets = useCallback(async () => {
    setLoadingDatasets(true);
    try {
      const res = await api.listDatasets();
      const list = res.datasets || [];
      setDatasets(list);
      setGlobalError('');
      setSelectedDatasetId((prev) => {
        if (prev && list.some((d) => d.dataset_id === prev)) return prev;
        return list[0]?.dataset_id || '';
      });
    } catch (err) {
      setGlobalError(err.message);
    } finally {
      setLoadingDatasets(false);
    }
  }, []);

  const refreshModels = useCallback(async () => {
    try {
      const res = await api.listModels();
      const list = res.models || [];
      setModels(list);
      setSelectedModelId((prev) => {
        if (prev && list.some((m) => m.model_id === prev)) return prev;
        return list[0]?.model_id || '';
      });
    } catch (err) {
      setGlobalError((prev) => prev || err.message);
    }
  }, []);

  const refreshHealth = useCallback(async () => {
    setHealthChecking(true);
    try {
      const res = await api.checkHealth();
      const prevStatus = lastStatusRef.current;
      lastStatusRef.current = res.status || 'healthy';
      setBackendHealth(res);
      setGlobalError('');
      if (prevStatus !== 'healthy' && res.status === 'healthy') {
        refreshDatasets();
        refreshModels();
      }
      return true;
    } catch (err) {
      lastStatusRef.current = 'offline';
      setBackendHealth({ status: 'offline', error: err.message });
      setGlobalError(err.message);
      return false;
    } finally {
      setHealthChecking(false);
    }
  }, [refreshDatasets, refreshModels]);

  const loadPreview = useCallback(async (datasetId) => {
    if (!datasetId) {
      setPreviewData(null);
      setPreviewError('');
      return;
    }
    setLoadingPreview(true);
    setPreviewError('');
    try {
      const res = await api.previewDataset(datasetId, 15);
      setPreviewData(res);
    } catch (err) {
      setPreviewData(null);
      setPreviewError(err.message);
    } finally {
      setLoadingPreview(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    let timerId = null;

    const scheduleNext = (isHealthy) => {
      if (!active) return;
      const delay = isHealthy ? HEALTHY_POLL_MS : OFFLINE_RETRY_MS;
      timerId = setTimeout(async () => {
        const ok = await refreshHealth();
        scheduleNext(ok);
      }, delay);
    };

    refreshHealth().then((ok) => {
      scheduleNext(ok);
    });

    return () => {
      active = false;
      if (timerId) clearTimeout(timerId);
    };
  }, [refreshHealth]);

  useEffect(() => {
    if (selectedDatasetId) {
      loadPreview(selectedDatasetId);
    } else {
      setPreviewData(null);
      setPreviewError('');
    }
  }, [selectedDatasetId, loadPreview]);

  const value = {
    backendHealth,
    healthChecking,
    datasets,
    loadingDatasets,
    selectedDatasetId,
    setSelectedDatasetId,
    previewData,
    setPreviewData,
    loadingPreview,
    previewError,
    edaResult,
    setEdaResult,
    models,
    selectedModelId,
    setSelectedModelId,
    latestPrediction,
    setLatestPrediction,
    nlpResult,
    setNlpResult,
    visionResult,
    setVisionResult,
    decisionReport,
    setDecisionReport,
    multimodalResult,
    setMultimodalResult,
    globalError,
    setGlobalError,
    refreshHealth,
    refreshDatasets,
    refreshModels,
    loadPreview,
  };

  return <PlatformContext.Provider value={value}>{children}</PlatformContext.Provider>;
}
