import React, { useState } from 'react';
import { Eye, UploadCloud } from 'lucide-react';
import { api } from '../services/api';

export default function VisionPage() {
  const [result, setResult] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setLoading(true);
    setPreviewUrl(URL.createObjectURL(file));
    try {
      const res = await api.inspectVisionImage(file);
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
        <h2 className="text-xl font-bold text-white">Computer Vision Pipeline</h2>
        <p className="text-xs text-slate-400 mt-1">
          Image preprocessing, RGB tensor normalization, channel statistics, and extensible pretrained model interface.
        </p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <label className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white cursor-pointer">
          <UploadCloud className="w-4 h-4" />
          {loading ? 'Processing Image...' : 'Upload Image (PNG / JPG / WEBP)'}
          <input type="file" accept=".png,.jpg,.jpeg,.bmp,.webp" onChange={handleUpload} className="hidden" />
        </label>
        {error && (
          <div className="p-3 rounded-lg bg-rose-950/60 border border-rose-700 text-xs text-rose-200">{error}</div>
        )}
      </div>

      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {previewUrl && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <img src={previewUrl} alt="Uploaded preview" className="max-h-72 mx-auto rounded-lg" />
            </div>
          )}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Eye className="w-4 h-4 text-emerald-400" />
              Preprocessing Metadata & Classification Status
            </h3>
            <div className="text-xs text-amber-300 font-mono">Status: {result.status}</div>
            <pre className="text-xs bg-slate-950 border border-slate-800 rounded-lg p-3 text-slate-300 overflow-x-auto">
              {JSON.stringify(result.preprocessing, null, 2)}
            </pre>
            <ul className="list-disc pl-5 text-xs text-slate-400 space-y-1">
              {result.requirements?.map((req, idx) => (
                <li key={idx}>{req}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
