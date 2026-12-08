import React, { useRef, useState } from 'react';
import { Database, Trash2, UploadCloud } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { formatBytes } from '../utils/formatters';

export default function DatasetUploadPanel({ onUploaded }) {
  const { datasets, selectedDatasetId, setSelectedDatasetId, refreshDatasets } = usePlatform();
  const fileInputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setSuccessMsg('');
    setUploading(true);
    try {
      const uploaded = await api.uploadDataset(file);
      await refreshDatasets();
      setSelectedDatasetId(uploaded.dataset_id);
      setSuccessMsg(`Uploaded ${uploaded.filename} (${uploaded.rows} rows, ${uploaded.columns} columns).`);
      if (onUploaded) onUploaded(uploaded);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDelete = async (datasetId) => {
    setError('');
    setSuccessMsg('');
    try {
      await api.deleteDataset(datasetId);
      await refreshDatasets();
      setSuccessMsg(`Deleted ${datasetId}.`);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white flex items-center gap-2">
            <Database className="w-4 h-4 text-blue-400" />
            Dataset Ingestion & Workspace
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Upload CSV or Excel (.xlsx/.xls) datasets or select an available dataset below.
          </p>
        </div>

        <div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={handleFileChange}
            className="hidden"
            id="dataset-file-input"
          />
          <label
            htmlFor="dataset-file-input"
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium cursor-pointer transition-colors ${
              uploading
                ? 'bg-slate-700 text-slate-300 cursor-wait'
                : 'bg-blue-600 hover:bg-blue-500 text-white'
            }`}
          >
            <UploadCloud className="w-4 h-4" />
            {uploading ? 'Uploading...' : 'Upload CSV / Excel'}
          </label>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700/60 text-rose-200 text-xs">
          {error}
        </div>
      )}
      {successMsg && (
        <div className="p-3 rounded-lg bg-emerald-950/60 border border-emerald-700/60 text-emerald-200 text-xs">
          {successMsg}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {datasets.map((ds) => {
          const active = ds.dataset_id === selectedDatasetId;
          return (
            <div
              key={ds.dataset_id}
              className={`rounded-lg border p-3 flex items-center justify-between gap-2 transition-colors cursor-pointer ${
                active
                  ? 'border-blue-500 bg-blue-950/40'
                  : 'border-slate-800 bg-slate-950/50 hover:border-slate-700'
              }`}
              onClick={() => setSelectedDatasetId(ds.dataset_id)}
            >
              <div className="min-w-0">
                <p className="text-sm font-medium text-white truncate">{ds.filename}</p>
                <div className="flex items-center gap-2 text-xs text-slate-400 mt-0.5">
                  <span className="uppercase px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 text-[10px]">
                    {ds.category}
                  </span>
                  <span>{formatBytes(ds.size_bytes)}</span>
                </div>
              </div>
              {ds.category !== 'sample' && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(ds.dataset_id);
                  }}
                  className="p-1.5 rounded text-slate-400 hover:text-rose-400 hover:bg-slate-800"
                  title="Delete dataset"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          );
        })}
        {datasets.length === 0 && (
          <p className="text-xs text-slate-400 col-span-full">
            No datasets found. Upload a CSV or Excel file to begin.
          </p>
        )}
      </div>
    </div>
  );
}
