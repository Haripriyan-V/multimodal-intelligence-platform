const API_BASE_URL =
  import.meta.env.REACT_APP_API_BASE_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1';

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData;
  const headers = isFormData
    ? { ...(options.headers || {}) }
    : { 'Content-Type': 'application/json', ...(options.headers || {}) };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof data.detail === 'string'
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((e) => e.msg || JSON.stringify(e)).join('; ')
          : data.error || `Request failed with status ${response.status}`;
    throw new Error(detail);
  }
  return data;
}

export const api = {
  baseUrl: API_BASE_URL,
  checkHealth: () => request('/health'),
  listDatasets: () => request('/datasets'),
  uploadDataset: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/datasets/upload', { method: 'POST', body: formData });
  },
  previewDataset: (datasetId, maxRows = 20) =>
    request(`/datasets/${encodeURIComponent(datasetId)}/preview?max_rows=${maxRows}`),
  deleteDataset: (datasetId) =>
    request(`/datasets/${encodeURIComponent(datasetId)}`, { method: 'DELETE' }),

  runEDA: (payload) =>
    request('/analysis/eda', { method: 'POST', body: JSON.stringify(payload) }),
  cleanDataset: (payload) =>
    request('/analysis/clean', { method: 'POST', body: JSON.stringify(payload) }),
  renderChart: (payload) =>
    request('/analysis/chart', { method: 'POST', body: JSON.stringify(payload) }),

  getAlgorithms: () => request('/ml/algorithms'),
  trainModel: (payload) =>
    request('/ml/train', { method: 'POST', body: JSON.stringify(payload) }),
  listModels: () => request('/ml/models'),
  getModel: (modelId) => request(`/ml/models/${encodeURIComponent(modelId)}`),
  predictWithModel: (payload) =>
    request('/ml/predict', { method: 'POST', body: JSON.stringify(payload) }),

  generateDecisionReport: (payload) =>
    request('/decision-support/generate', { method: 'POST', body: JSON.stringify(payload) }),

  getAiCapabilities: () => request('/ai/capabilities'),
  analyzeTextNlp: (payload) =>
    request('/ai/nlp/analyze', { method: 'POST', body: JSON.stringify(payload) }),
  inspectVisionImage: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/ai/vision/inspect', { method: 'POST', body: formData });
  },
  previewGenAiPrompt: (payload) =>
    request('/ai/genai/prompt-preview', { method: 'POST', body: JSON.stringify(payload) }),
};
