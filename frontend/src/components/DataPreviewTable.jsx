import React from 'react';
import { Loader2, Table } from 'lucide-react';
import { usePlatform } from '../hooks/usePlatform';
import { EmptyHint, ErrorBanner } from './SimpleUi';

function friendlyTypeLabel(dtype) {
  const s = String(dtype || '').toLowerCase();
  if (s.includes('int') || s.includes('float')) return 'Number';
  if (s.includes('bool')) return 'Yes / No';
  if (s.includes('date') || s.includes('time')) return 'Date / Time';
  return 'Text / Category';
}

export default function DataPreviewTable({ previewData, title = 'Preview Your Data' }) {
  const { loadingPreview, previewError } = usePlatform();

  if (loadingPreview) {
    return (
      <div className="bg-white border border-[#d0d7de] rounded-md p-5 flex items-center gap-2 text-xs text-[#59636e]">
        <Loader2 className="w-4 h-4 animate-spin text-[#0969da]" />
        Loading a preview of your spreadsheet...
      </div>
    );
  }

  if (previewError) {
    return <ErrorBanner message={`Unable to preview this file: ${previewError}`} />;
  }

  if (!previewData) {
    return (
      <EmptyHint
        title="No file selected yet"
        description="Choose a sample spreadsheet or upload your own CSV or Excel file above to see your rows and columns."
      />
    );
  }

  const columns = previewData.column_names || [];
  const rows = previewData.preview || [];

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
      <div className="bg-teal-50/70 px-5 py-3.5 border-b border-teal-200 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[16px] sm:text-[17px] font-semibold text-slate-900 flex items-center gap-2">
            <Table className="w-4 h-4 text-[#0D9488]" />
            {title}
          </h2>
          <p className="text-[13px] text-slate-600 mt-0.5">
            Showing the first {rows.length} rows so you can verify columns, data types, and blank cells.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-[12.5px] text-slate-700">
          <span className="px-2.5 py-0.5 rounded-full bg-white border border-teal-200 font-medium">
            {previewData.rows} rows
          </span>
          <span className="px-2.5 py-0.5 rounded-full bg-white border border-teal-200 font-medium">
            {previewData.columns} columns
          </span>
          <span className="px-2.5 py-0.5 rounded-full bg-white border border-teal-200 font-medium">
            {previewData.duplicate_rows ?? 0} duplicates
          </span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full text-[13.5px] text-left">
          <thead className="bg-[#f6f8fa] text-[#1f2328] border-b border-[#d0d7de]">
            <tr>
              {columns.map((col) => (
                <th key={col} className="px-3.5 py-2.5 font-semibold whitespace-nowrap">
                  <div>{col}</div>
                  <div className="text-[11.5px] font-normal text-[#59636e]">
                    {friendlyTypeLabel(previewData.dtypes?.[col])}
                    {previewData.missing_counts?.[col] > 0
                      ? ` • ${previewData.missing_counts[col]} blank`
                      : ''}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#eaeef2]">
            {rows.map((row, idx) => (
              <tr key={idx} className="hover:bg-[#f6f8fa]">
                {columns.map((col) => (
                  <td key={col} className="px-3.5 py-2 text-[#1f2328] whitespace-nowrap">
                    {row[col] === null || row[col] === undefined ? (
                      <span className="italic text-[#9a6700]">blank</span>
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
