export function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** idx).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export function formatMetricValue(val) {
  if (val === null || val === undefined) return 'N/A';
  if (typeof val === 'number') {
    return Number.isInteger(val) ? val.toLocaleString() : val.toFixed(4).replace(/\.?0+$/, '');
  }
  return String(val);
}

export function formatLabel(text) {
  return String(text || '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function parseTypedValue(rawValue, isNumeric) {
  if (rawValue === '' || rawValue === null || rawValue === undefined) return rawValue;
  if (isNumeric) {
    const num = Number(rawValue);
    return Number.isNaN(num) ? rawValue : num;
  }
  return String(rawValue);
}

export function downloadTextFile(filename, content, mimeType = 'text/plain;charset=utf-8') {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function describeMetricPlainly(key, val) {
  if (val === null || val === undefined || typeof val !== 'number') return null;
  const pct = Math.round(val * 100);
  switch (key) {
    case 'accuracy':
      return `Got about ${pct} out of 100 test examples right.`;
    case 'precision':
    case 'precision_weighted':
      return `When predicting a match, it was right about ${pct}% of the time.`;
    case 'recall':
    case 'recall_weighted':
      return `Found about ${pct}% of all actual matches in the test data.`;
    case 'f1_score':
    case 'f1_weighted':
      return `Balanced accuracy score (${pct}%) combining precision and coverage.`;
    case 'roc_auc':
      return `Separates categories reliably (${pct}% ranking strength; 100% is ideal).`;
    case 'r2':
      return `Explains about ${Math.max(0, Math.round(val * 100))}% of the variation in the numbers.`;
    case 'mae':
      return `Average prediction error is around ${formatMetricValue(val)} units.`;
    case 'rmse':
      return `Typical prediction error spread is ${formatMetricValue(val)} units.`;
    case 'silhouette_score':
      return val >= 0.5
        ? 'Groups are fairly distinct and well separated.'
        : val >= 0.25
          ? 'Groups show moderate separation with some overlap.'
          : 'Groups overlap closely; consider changing the number of groups.';
    default:
      return null;
  }
}
