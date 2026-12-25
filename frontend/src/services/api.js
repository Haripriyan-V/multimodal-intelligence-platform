const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  import.meta.env.REACT_APP_API_BASE_URL ||
  'http://localhost:8000/api/v1'
).replace(/\/+$/, '');

const DEFAULT_TIMEOUT_MS = 30000;
const LONG_TIMEOUT_MS = 180000;

async function request(path, options = {}, timeoutMs = DEFAULT_TIMEOUT_MS) {
  const isFormData = options.body instanceof FormData;
  const headers = isFormData
    ? { ...(options.headers || {}) }
    : { 'Content-Type': 'application/json', ...(options.headers || {}) };

  const controller = new AbortController();
  const timerId = setTimeout(() => controller.abort(), timeoutMs);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('Request timed out. The backend server took too long to respond.');
    }
    throw new Error(
      `Backend server is unavailable or blocked by CORS (${API_BASE_URL}). Verify FastAPI is running and allows this origin.`
    );
  } finally {
    clearTimeout(timerId);
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const rawDetail =
      typeof data.detail === 'string'
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((e) => e.msg || JSON.stringify(e)).join('; ')
          : '';

    if (response.status === 404) {
      throw new Error(rawDetail || `Invalid API endpoint or resource not found (404): ${path}`);
    }
    if (response.status === 413) {
      throw new Error(rawDetail || 'File exceeds upload size limit.');
    }
    if (response.status >= 500) {
      throw new Error(rawDetail || `Backend server error (${response.status}).`);
    }
    throw new Error(rawDetail || data.error || `Request failed with status ${response.status}.`);
  }
  return data;
}

export const api = {
  baseUrl: API_BASE_URL,
  checkHealth: () => request('/health', {}, 8000),
  listDatasets: () => request('/datasets'),
  uploadDataset: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/datasets/upload', { method: 'POST', body: formData }, LONG_TIMEOUT_MS);
  },
  previewDataset: (datasetId, maxRows = 20) =>
    request(`/datasets/${encodeURIComponent(datasetId)}/preview?max_rows=${maxRows}`),
  getDatasetDownloadUrl: (datasetId) =>
    `${API_BASE_URL}/datasets/${encodeURIComponent(datasetId)}/download`,
  deleteDataset: (datasetId) =>
    request(`/datasets/${encodeURIComponent(datasetId)}`, { method: 'DELETE' }),

  runEDA: (payload) =>
    request('/analysis/eda', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  cleanDataset: (payload) =>
    request('/analysis/clean', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  engineerFeatures: (payload) =>
    request('/analysis/engineer', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  renderChart: (payload) =>
    request('/analysis/chart', { method: 'POST', body: JSON.stringify(payload) }),

  getAlgorithms: () => request('/ml/algorithms'),
  suggestMlTask: (datasetId, targetColumn) =>
    request(
      `/ml/suggest-task?dataset_id=${encodeURIComponent(datasetId)}&target_column=${encodeURIComponent(targetColumn)}`
    ),
  trainModel: (payload) =>
    request('/ml/train', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  compareModels: (payload) =>
    request('/ml/compare', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  listModels: () => request('/ml/models'),
  getModel: (modelId) => request(`/ml/models/${encodeURIComponent(modelId)}`),
  predictWithModel: (payload) =>
    request('/ml/predict', { method: 'POST', body: JSON.stringify(payload) }),

  generateDecisionReport: (payload) =>
    request('/decision-support/generate', { method: 'POST', body: JSON.stringify(payload) }),

  getAiCapabilities: () => request('/ai/capabilities'),
  analyzeTextNlp: (payload) =>
    request('/ai/nlp/analyze', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  runNlpTask: (payload) =>
    request('/ai/nlp/run', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  uploadAnalyzeNlp: (formData) =>
    request('/ai/nlp/upload-analyze', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),

  inspectVisionImage: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/ai/vision/inspect', { method: 'POST', body: formData }, LONG_TIMEOUT_MS);
  },
  runVisionImage: (formData) =>
    request('/ai/vision/image', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),
  runVisionVideo: (formData) =>
    request('/ai/vision/video', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),

  previewGenAiPrompt: (payload) =>
    request('/ai/genai/prompt-preview', { method: 'POST', body: JSON.stringify(payload) }),
  runGenAiAssistant: (payload) =>
    request('/ai/genai/assistant', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),
  runGenAiAssistantUpload: (formData) =>
    request('/ai/genai/assistant/upload', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),
  clearGenAiSession: (sessionId) =>
    request(`/ai/genai/assistant/${encodeURIComponent(sessionId)}`, { method: 'DELETE' }),
  uploadRagDocuments: (formData) =>
    request('/ai/rag/documents', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),
  listRagDocuments: (collectionId = 'default') =>
    request(`/ai/rag/documents?collection_id=${encodeURIComponent(collectionId)}`),
  clearRagDocuments: (collectionId = 'default') =>
    request(`/ai/rag/documents?collection_id=${encodeURIComponent(collectionId)}`, {
      method: 'DELETE',
    }),
  queryRagDocuments: (payload) =>
    request('/ai/rag/query', { method: 'POST', body: JSON.stringify(payload) }, LONG_TIMEOUT_MS),

  getMultimodalScenarios: () => request('/multimodal/scenarios'),
  runMultimodalAnalysis: (formData) =>
    request('/multimodal/analyze', { method: 'POST', body: formData }, LONG_TIMEOUT_MS),
};
