import React, { useRef, useState } from 'react';
import { Database, Download, Loader2, RefreshCw, Trash2, Upload } from 'lucide-react';
import { api } from '../services/api';
import { usePlatform } from '../hooks/usePlatform';
import { formatBytes } from '../utils/formatters';
import { ErrorBanner } from './SimpleUi';

const ALLOWED_EXTENSIONS = ['.csv', '.xlsx', '.xls'];
const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;

export default function DatasetUploadPanel({ onUploaded }) {
  const {
    backendHealth,
    datasets,
    loadingDatasets,
    selectedDatasetId,
    setSelectedDatasetId,
    refreshDatasets,
    refreshHealth,
    globalError,
  } = usePlatform();

  const fileInputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState('');
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const isOffline = backendHealth?.status === 'offline';

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setSuccessMsg('');

    const lowerName = file.name.toLowerCase();
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    if (!hasValidExt) {
      setError('That file format is not supported. Please choose a CSV or Excel (.xlsx, .xls) file.');
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    if (file.size === 0) {
      setError('The selected file appears to be empty. Please choose a file with rows of data.');
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    if (file.size > MAX_UPLOAD_BYTES) {
      setError('This file is larger than 25 MB. Please upload a smaller spreadsheet.');
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    setUploading(true);
    try {
      const uploaded = await api.uploadDataset(file);
      await refreshDatasets();
      setSelectedDatasetId(uploaded.dataset_id);
      setSuccessMsg(
        `Uploaded "${uploaded.filename}" successfully (${uploaded.rows} rows and ${uploaded.columns} columns).`
      );
      if (onUploaded) onUploaded(uploaded);
    } catch (err) {
      setError(
        err.message.toLowerCase().includes('unavailable') ||
          err.message.toLowerCase().includes('cors') ||
          err.message.toLowerCase().includes('exceeds') ||
          err.message.toLowerCase().includes('unsupported')
          ? err.message
          : `Could not upload file: ${err.message}`
      );
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDelete = async (datasetId) => {
    setError('');
    setSuccessMsg('');
    setDeletingId(datasetId);
    try {
      await api.deleteDataset(datasetId);
      await refreshDatasets();
      setSuccessMsg(`Removed file "${datasetId}".`);
    } catch (err) {
      setError(`Could not remove file: ${err.message}`);
    } finally {
      setDeletingId('');
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
      <div className="bg-teal-50/70 px-5 py-3.5 border-b border-teal-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-[16px] sm:text-[17px] font-semibold text-slate-900 flex items-center gap-2">
            <span className="h-8 w-8 rounded-lg bg-teal-100 text-[#0D9488] flex items-center justify-center shrink-0">
              <Database className="w-4 h-4" />
            </span>
            1. Data Collection — Choose or Upload a Spreadsheet
          </h2>
          <p className="text-[13px] text-slate-600 mt-0.5">
            Select a built-in sample dataset or upload your own CSV / Excel (.xlsx, .xls) file (up to 25 MB).
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => {
              refreshHealth();
              refreshDatasets();
            }}
            disabled={loadingDatasets}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-[13.5px] font-medium text-slate-800 disabled:opacity-50"
            title="Refresh file list"
          >
            <RefreshCw className={`w-4 h-4 ${loadingDatasets ? 'animate-spin' : ''}`} />
            Refresh
          </button>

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
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-[13.5px] font-semibold cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] ${
              uploading
                ? 'bg-slate-200 text-slate-600 cursor-wait'
                : 'bg-[#0D9488] hover:bg-teal-700 text-white shadow-sm'
            }`}
          >
            {uploading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Upload className="w-4 h-4" />
            )}
            {uploading ? 'Uploading...' : 'Upload Spreadsheet'}
          </label>
        </div>
      </div>

      <div className="p-5 space-y-3">
        {isOffline && (
          <div className="p-3 rounded-md bg-[#ffebe9] border border-[#ff8182] text-[#cf222e] text-xs flex items-center justify-between gap-2">
            <span>
              {globalError || 'The backend server is offline. Please start the server and try again.'}
            </span>
            <button
              type="button"
              onClick={refreshHealth}
              className="underline font-medium shrink-0"
            >
              Retry Connection
            </button>
          </div>
        )}
        {!isOffline && <ErrorBanner message={globalError} />}
        <ErrorBanner message={error} />
        {successMsg && (
          <div
            role="status"
            className="p-3 rounded-md bg-[#dafbe1] border border-[#4ac26b] text-[#116329] text-xs"
          >
            {successMsg}
          </div>
        )}

        {loadingDatasets && datasets.length === 0 ? (
          <div className="flex items-center gap-2 text-xs text-[#59636e] py-2">
            <Loader2 className="w-4 h-4 animate-spin text-[#0969da]" />
            Loading your spreadsheets...
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {datasets.map((ds) => {
              const active = ds.dataset_id === selectedDatasetId;
              const categoryLabel =
                ds.category === 'processed'
                  ? 'Cleaned'
                  : ds.category === 'sample'
                    ? 'Sample'
                    : 'Uploaded';
              return (
                <div
                  key={ds.dataset_id}
                  role="button"
                  tabIndex={0}
                  aria-pressed={active}
                  onClick={() => setSelectedDatasetId(ds.dataset_id)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      setSelectedDatasetId(ds.dataset_id);
                    }
                  }}
                  className={`rounded-lg border p-3 flex items-center justify-between gap-2 cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] ${
                    active
                      ? 'border-[#0D9488] bg-teal-50/70'
                      : 'border-slate-200 bg-white hover:bg-slate-50'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="text-[13.5px] font-medium text-[#1f2328] truncate">{ds.filename}</div>
                    <div className="flex items-center gap-2 text-[12px] text-[#59636e] mt-0.5">
                      <span className="px-1.5 py-0.2 rounded bg-[#f6f8fa] border border-[#d0d7de] text-[#59636e] text-[11px]">
                        {categoryLabel}
                      </span>
                      <span>{formatBytes(ds.size_bytes)}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <a
                      href={api.getDatasetDownloadUrl(ds.dataset_id)}
                      download={ds.filename}
                      onClick={(e) => e.stopPropagation()}
                      className="p-1.5 rounded text-[#59636e] hover:text-[#0969da] hover:bg-white"
                      title={`Download ${ds.filename}`}
                      aria-label={`Download ${ds.filename}`}
                    >
                      <Download className="w-3.5 h-3.5" />
                    </a>
                    {ds.category !== 'sample' && (
                      <button
                        type="button"
                        disabled={deletingId === ds.dataset_id}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(ds.dataset_id);
                        }}
                        className="p-1.5 rounded text-[#59636e] hover:text-[#cf222e] hover:bg-[#ffebe9] disabled:opacity-50"
                        title="Remove uploaded file"
                        aria-label={`Remove ${ds.filename}`}
                      >
                        {deletingId === ds.dataset_id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <Trash2 className="w-3.5 h-3.5" />
                        )}
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
            {datasets.length === 0 && !loadingDatasets && (
              <p className="text-xs text-[#59636e] col-span-full">
                No spreadsheets yet. Click &ldquo;Upload Spreadsheet&rdquo; above to add a CSV or Excel file.
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
