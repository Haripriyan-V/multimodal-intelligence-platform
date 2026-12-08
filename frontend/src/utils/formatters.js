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
