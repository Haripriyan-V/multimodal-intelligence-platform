import React from 'react';
import { Table } from 'lucide-react';

export default function DataPreviewTable({ previewData, title = 'Dataset Preview' }) {
  if (!previewData) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-sm text-slate-400">
        Select a dataset to inspect its schema and sample rows.
      </div>
    );
  }

  const columns = previewData.column_names || [];
  const rows = previewData.preview || [];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-base font-semibold text-white flex items-center gap-2">
          <Table className="w-4 h-4 text-sky-400" />
          {title}
        </h3>
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="px-2.5 py-1 rounded-full bg-slate-800 text-slate-200">
            {previewData.rows} rows
          </span>
          <span className="px-2.5 py-1 rounded-full bg-slate-800 text-slate-200">
            {previewData.columns} columns
          </span>
          <span className="px-2.5 py-1 rounded-full bg-slate-800 text-slate-200">
            {previewData.duplicate_rows ?? 0} duplicates
          </span>
        </div>
      </div>

      <div className="overflow-x-auto border border-slate-800 rounded-lg">
        <table className="min-w-full text-xs text-left">
          <thead className="bg-slate-950 text-slate-300 border-b border-slate-800">
            <tr>
              {columns.map((col) => (
                <th key={col} className="px-3 py-2.5 font-medium whitespace-nowrap">
                  <div>{col}</div>
                  <div className="text-[10px] font-normal text-slate-500">
                    {previewData.dtypes?.[col] || ''}
                    {previewData.missing_counts?.[col] > 0
                      ? ` • ${previewData.missing_counts[col]} missing`
                      : ''}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {rows.map((row, idx) => (
              <tr key={idx} className="hover:bg-slate-800/40">
                {columns.map((col) => (
                  <td key={col} className="px-3 py-2 text-slate-200 whitespace-nowrap">
                    {row[col] === null || row[col] === undefined ? (
                      <span className="italic text-amber-400/80">null</span>
                    ) : (
                      String(row[col])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
