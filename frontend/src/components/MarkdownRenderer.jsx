import React, { useState } from 'react';
import { Check, Copy } from 'lucide-react';

const LATEX_SYMBOLS = {
  '\\times': '×',
  '\\cdot': '·',
  '\\div': '÷',
  '\\pm': '±',
  '\\mp': '∓',
  '\\approx': '≈',
  '\\neq': '≠',
  '\\ne': '≠',
  '\\leq': '≤',
  '\\le': '≤',
  '\\geq': '≥',
  '\\ge': '≥',
  '\\rightarrow': '→',
  '\\to': '→',
  '\\leftarrow': '←',
  '\\Rightarrow': '⇒',
  '\\leftrightarrow': '↔',
  '\\infty': '∞',
  '\\sum': '∑',
  '\\prod': '∏',
  '\\int': '∫',
  '\\partial': '∂',
  '\\nabla': '∇',
  '\\in': '∈',
  '\\notin': '∉',
  '\\subset': '⊂',
  '\\subseteq': '⊆',
  '\\cup': '∪',
  '\\cap': '∩',
  '\\forall': '∀',
  '\\exists': '∃',
  '\\alpha': 'α',
  '\\beta': 'β',
  '\\gamma': 'γ',
  '\\delta': 'δ',
  '\\epsilon': 'ε',
  '\\theta': 'θ',
  '\\lambda': 'λ',
  '\\mu': 'μ',
  '\\pi': 'π',
  '\\sigma': 'σ',
  '\\tau': 'τ',
  '\\phi': 'φ',
  '\\omega': 'ω',
  '\\Delta': 'Δ',
  '\\Sigma': 'Σ',
  '\\Omega': 'Ω',
  '\\percent': '%',
  '\\%': '%',
};

function normalizeLatexToText(expr) {
  let out = String(expr || '').trim();
  // Replace \frac{a}{b} cleanly (supports simple non-nested braces)
  out = out.replace(/\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, '($1) / ($2)');
  out = out.replace(/\\sqrt\s*\{([^{}]+)\}/g, '√($1)');
  out = out.replace(/\\text\s*\{([^{}]*)\}/g, '$1');
  out = out.replace(/\\mathrm\s*\{([^{}]*)\}/g, '$1');
  out = out.replace(/\\mathbf\s*\{([^{}]*)\}/g, '$1');
  for (const [cmd, sym] of Object.entries(LATEX_SYMBOLS)) {
    out = out.split(cmd).join(sym);
  }
  out = out.replace(/\\([a-zA-Z]+)/g, '$1');
  return out;
}

function renderMathNodes(expr, keyPrefix = 'm') {
  const cleaned = normalizeLatexToText(expr);
  const parts = [];
  const scriptRe = /(\^\{[^{}]+\}|\^[A-Za-z0-9+-]+|_\{[^{}]+\}|_[A-Za-z0-9+-]+)/g;
  let lastIdx = 0;
  let match;
  let idx = 0;

  while ((match = scriptRe.exec(cleaned)) !== null) {
    if (match.index > lastIdx) {
      parts.push(cleaned.slice(lastIdx, match.index));
    }
    const token = match[0];
    const isSup = token.startsWith('^');
    const inner = token.slice(1).replace(/^\{|\}$/g, '');
    parts.push(
      isSup ? (
        <sup key={`${keyPrefix}_sup_${idx++}`} className="text-[11px]">
          {inner}
        </sup>
      ) : (
        <sub key={`${keyPrefix}_sub_${idx++}`} className="text-[11px]">
          {inner}
        </sub>
      )
    );
    lastIdx = scriptRe.lastIndex;
  }
  if (lastIdx < cleaned.length) {
    parts.push(cleaned.slice(lastIdx));
  }
  return parts;
}

function isSafeHref(url) {
  const trimmed = String(url || '').trim();
  return (
    trimmed.startsWith('https://') ||
    trimmed.startsWith('http://') ||
    trimmed.startsWith('/') ||
    trimmed.startsWith('#')
  );
}

/**
 * Render clean inline Markdown without dangerouslySetInnerHTML.
 * Handles inline code, links, math expressions, bold, italic, strikethrough,
 * and cleans stray unbalanced bold markers from imperfect LLM text.
 */
function renderInline(text, keyPrefix = 'in') {
  if (!text) return null;
  // Clean obvious broken dangling bold tokens if unbalanced count is odd
  let source = String(text);
  const boldMatches = source.match(/\*\*/g);
  if (boldMatches && boldMatches.length % 2 === 1) {
    const lastPos = source.lastIndexOf('**');
    source = source.slice(0, lastPos) + source.slice(lastPos + 2);
  }

  const nodes = [];
  let i = 0;
  let segIdx = 0;
  let buffer = '';

  const flushBuffer = () => {
    if (buffer) {
      nodes.push(buffer);
      buffer = '';
    }
  };

  while (i < source.length) {
    // Escaped markdown punctuation like \* or \#
    if (source[i] === '\\' && i + 1 < source.length && /[*_`~#$[\]()]/.test(source[i + 1])) {
      buffer += source[i + 1];
      i += 2;
      continue;
    }

    // Inline code span `...`
    if (source[i] === '`') {
      const end = source.indexOf('`', i + 1);
      if (end > i + 1) {
        flushBuffer();
        nodes.push(
          <code
            key={`${keyPrefix}_c_${segIdx++}`}
            className="px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono text-[12.5px] text-slate-800"
          >
            {source.slice(i + 1, end)}
          </code>
        );
        i = end + 1;
        continue;
      }
      // Stray backtick
      i += 1;
      continue;
    }

    // Inline LaTeX \(...\)
    if (source.startsWith('\\(', i)) {
      const end = source.indexOf('\\)', i + 2);
      if (end > i + 2) {
        flushBuffer();
        nodes.push(
          <span
            key={`${keyPrefix}_lm_${segIdx++}`}
            className="font-serif italic text-slate-900 bg-slate-50 px-1 rounded"
          >
            {renderMathNodes(source.slice(i + 2, end), `${keyPrefix}_lm_${segIdx}`)}
          </span>
        );
        i = end + 2;
        continue;
      }
    }

    // Inline math $...$ (guard against currency like "$50 to $100")
    if (source[i] === '$' && source[i + 1] !== '$' && i + 1 < source.length && !/\s/.test(source[i + 1])) {
      const end = source.indexOf('$', i + 1);
      if (end > i + 1) {
        const candidate = source.slice(i + 1, end);
        const isCurrencyRange = /^\d[\d,.]*(?:\s*(?:to|and|-)\s*|\s*$)/.test(candidate);
        if (!isCurrencyRange && !/\s$/.test(candidate) && candidate.length <= 120) {
          flushBuffer();
          nodes.push(
            <span
              key={`${keyPrefix}_dm_${segIdx++}`}
              className="font-serif text-slate-900 bg-slate-50 px-1 rounded"
            >
              {renderMathNodes(candidate, `${keyPrefix}_dm_${segIdx}`)}
            </span>
          );
          i = end + 1;
          continue;
        }
      }
    }

    // Markdown link [label](url)
    if (source[i] === '[') {
      const closeBracket = source.indexOf(']', i + 1);
      if (closeBracket > i + 1 && source[closeBracket + 1] === '(') {
        const closeParen = source.indexOf(')', closeBracket + 2);
        if (closeParen > closeBracket + 2) {
          const label = source.slice(i + 1, closeBracket);
          const url = source.slice(closeBracket + 2, closeParen);
          flushBuffer();
          if (isSafeHref(url)) {
            nodes.push(
              <a
                key={`${keyPrefix}_a_${segIdx++}`}
                href={url.trim()}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[#6D28D9] underline decoration-violet-300 hover:text-violet-900 font-medium"
              >
                {renderInline(label, `${keyPrefix}_al_${segIdx}`)}
              </a>
            );
          } else {
            nodes.push(label);
          }
          i = closeParen + 1;
          continue;
        }
      }
    }

    // Bold + italic ***...***
    if (source.startsWith('***', i)) {
      const end = source.indexOf('***', i + 3);
      if (end > i + 3) {
        flushBuffer();
        nodes.push(
          <strong key={`${keyPrefix}_bi_${segIdx++}`} className="font-semibold italic text-slate-900">
            {renderInline(source.slice(i + 3, end), `${keyPrefix}_bi_${segIdx}`)}
          </strong>
        );
        i = end + 3;
        continue;
      }
    }

    // Bold **...** or __...__
    if (source.startsWith('**', i) || source.startsWith('__', i)) {
      const marker = source.slice(i, i + 2);
      const end = source.indexOf(marker, i + 2);
      if (end > i + 2) {
        flushBuffer();
        nodes.push(
          <strong key={`${keyPrefix}_b_${segIdx++}`} className="font-semibold text-slate-900">
            {renderInline(source.slice(i + 2, end), `${keyPrefix}_b_${segIdx}`)}
          </strong>
        );
        i = end + 2;
        continue;
      }
    }

    // Italic *...* (avoid breaking arithmetic like 3 * 4)
    if (source[i] === '*' && source[i + 1] !== '*' && !/\s/.test(source[i + 1] || '')) {
      const end = source.indexOf('*', i + 1);
      if (end > i + 1 && !/\s/.test(source[end - 1])) {
        flushBuffer();
        nodes.push(
          <em key={`${keyPrefix}_em_${segIdx++}`} className="italic text-slate-800">
            {renderInline(source.slice(i + 1, end), `${keyPrefix}_em_${segIdx}`)}
          </em>
        );
        i = end + 1;
        continue;
      }
    }

    // Strikethrough ~~...~~
    if (source.startsWith('~~', i)) {
      const end = source.indexOf('~~', i + 2);
      if (end > i + 2) {
        flushBuffer();
        nodes.push(
          <del key={`${keyPrefix}_del_${segIdx++}`} className="line-through text-slate-500">
            {renderInline(source.slice(i + 2, end), `${keyPrefix}_del_${segIdx}`)}
          </del>
        );
        i = end + 2;
        continue;
      }
    }

    buffer += source[i];
    i += 1;
  }

  flushBuffer();
  return nodes;
}

function CodeBlock({ language, code }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    navigator.clipboard?.writeText(code).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    });
  };
  return (
    <div className="my-3 rounded-lg border border-slate-200 bg-slate-900 text-slate-100 overflow-hidden shadow-sm">
      <div className="flex items-center justify-between px-3.5 py-1.5 bg-slate-800 border-b border-slate-700 text-[12px] text-slate-300">
        <span className="font-mono uppercase tracking-wide">{language || 'code'}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 text-slate-300 hover:text-white transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className="p-3.5 overflow-x-auto text-[13px] font-mono leading-[1.55]">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function splitTableRow(line) {
  let trimmed = line.trim();
  if (trimmed.startsWith('|')) trimmed = trimmed.slice(1);
  if (trimmed.endsWith('|')) trimmed = trimmed.slice(0, -1);
  return trimmed.split('|').map((cell) => cell.trim());
}

function isTableSeparator(line) {
  const trimmed = line.trim();
  if (!trimmed.includes('-')) return false;
  const cells = splitTableRow(trimmed);
  return cells.length > 0 && cells.every((c) => /^:?-{2,}:?$/.test(c));
}

function parseTableAlignments(sepLine) {
  return splitTableRow(sepLine).map((c) => {
    if (c.startsWith(':') && c.endsWith(':')) return 'text-center';
    if (c.endsWith(':')) return 'text-right';
    return 'text-left';
  });
}

function renderCellContent(cellText, keyPrefix) {
  const segments = String(cellText || '').split(/<br\s*\/?>/i);
  if (segments.length === 1) {
    return renderInline(segments[0], keyPrefix);
  }
  return segments.map((seg, i) => (
    <React.Fragment key={`${keyPrefix}_br_${i}`}>
      {i > 0 && <br />}
      {renderInline(seg.trim(), `${keyPrefix}_seg_${i}`)}
    </React.Fragment>
  ));
}

/**
 * Convert LLM Markdown response into clean formatted text for clipboard copying,
 * removing noisy raw Markdown syntax (###, **, ---, fences) while preserving structure.
 */
export function formatMarkdownForCopy(markdown) {
  if (!markdown) return '';
  const lines = String(markdown).replace(/\r\n/g, '\n').split('\n');
  const out = [];
  let inCode = false;

  for (let idx = 0; idx < lines.length; idx++) {
    const raw = lines[idx];
    const trimmed = raw.trim();

    if (trimmed.startsWith('```')) {
      inCode = !inCode;
      continue;
    }
    if (inCode) {
      out.push(raw);
      continue;
    }

    if (/^([-*_]){3,}\s*$/.test(trimmed)) {
      continue;
    }

    // Strip table separator rows cleanly
    if (isTableSeparator(trimmed) && idx > 0 && lines[idx - 1].includes('|')) {
      continue;
    }
    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      const cells = splitTableRow(trimmed).map((c) =>
        c
          .replace(/\*\*(.+?)\*\*/g, '$1')
          .replace(/`([^`]+)`/g, '$1')
      );
      out.push(cells.join(' | '));
      continue;
    }

    let line = raw;
    // Headings -> readable plain uppercase/title line without #
    const hMatch = line.match(/^\s{0,3}#{1,6}\s*(.+?)\s*#*$/);
    if (hMatch) {
      if (out.length > 0 && out[out.length - 1] !== '') out.push('');
      line = hMatch[1];
    } else {
      // Bullet list markers -> clean bullet glyph
      line = line.replace(/^(\s*)[-*+]\s+/, '$1• ');
    }

    line = line
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1 ($2)')
      .replace(/\*\*\*(.+?)\*\*\*/g, '$1')
      .replace(/\*\*(.+?)\*\*/g, '$1')
      .replace(/__(.+?)__/g, '$1')
      .replace(/(^|\s)\*([^*\s][^*]*?[^*\s])\*(?=\s|$|[.,;:!?])/g, '$1$2')
      .replace(/`([^`]+)`/g, '$1')
      .replace(/\$\$(.+?)\$\$/g, (_, m) => normalizeLatexToText(m))
      .replace(/\\\[(.+?)\\\]/g, (_, m) => normalizeLatexToText(m))
      .replace(/\\\((.+?)\\\)/g, (_, m) => normalizeLatexToText(m));

    out.push(line);
  }

  return out
    .join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

export default function MarkdownRenderer({ content, className = '' }) {
  if (!content || !String(content).trim()) return null;

  const lines = String(content).replace(/\r\n/g, '\n').split('\n');
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // 1. Fenced code block ```...```
    if (trimmed.startsWith('```')) {
      const lang = trimmed.slice(3).trim();
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length && lines[i].trim().startsWith('```')) {
        i += 1;
      }
      blocks.push(<CodeBlock key={`blk_${blocks.length}`} language={lang} code={codeLines.join('\n')} />);
      continue;
    }

    // 2. Display math block $$...$$ or \[...\]
    if (trimmed.startsWith('$$') || trimmed.startsWith('\\[')) {
      const isBracket = trimmed.startsWith('\\[');
      const closeTok = isBracket ? '\\]' : '$$';
      let expr = trimmed.slice(2);
      if (expr.includes(closeTok)) {
        expr = expr.slice(0, expr.indexOf(closeTok));
        i += 1;
      } else {
        const mathLines = [expr];
        i += 1;
        while (i < lines.length && !lines[i].includes(closeTok)) {
          mathLines.push(lines[i]);
          i += 1;
        }
        if (i < lines.length) {
          const tail = lines[i];
          mathLines.push(tail.slice(0, tail.indexOf(closeTok)));
          i += 1;
        }
        expr = mathLines.join(' ');
      }
      blocks.push(
        <div
          key={`blk_${blocks.length}`}
          className="my-2.5 px-4 py-2.5 rounded-lg bg-slate-50 border border-slate-200 font-serif text-[14.5px] text-slate-900 overflow-x-auto text-center"
        >
          {renderMathNodes(expr, `math_${blocks.length}`)}
        </div>
      );
      continue;
    }

    // 3. Horizontal rule (---, ***, ___) - skip leading/trailing dividers
    if (/^([-*_]){3,}\s*$/.test(trimmed)) {
      const hasMoreContent = lines.slice(i + 1).some((l) => l.trim().length > 0);
      if (blocks.length > 0 && hasMoreContent) {
        blocks.push(<hr key={`blk_${blocks.length}`} className="my-3.5 border-slate-200" />);
      }
      i += 1;
      continue;
    }

    // 4. Headings (# .. ####)
    const headingMatch = trimmed.match(/^(#{1,6})\s*(.+?)\s*#*$/);
    if (headingMatch && headingMatch[2]) {
      const level = headingMatch[1].length;
      const headingText = headingMatch[2];
      const clsMap = {
        1: 'text-[17px] font-semibold text-slate-900 mt-4 mb-1.5 first:mt-0 leading-[1.35]',
        2: 'text-[15.5px] font-semibold text-slate-900 mt-3.5 mb-1.5 first:mt-0 leading-[1.35]',
        3: 'text-[14.5px] font-semibold text-slate-900 mt-3 mb-1 first:mt-0 leading-[1.4]',
      };
      const cls = clsMap[level] || 'text-[14px] font-semibold text-slate-800 mt-2.5 mb-1 first:mt-0 leading-[1.4]';
      const Tag = level === 1 ? 'h2' : level === 2 ? 'h3' : 'h4';
      blocks.push(
        <Tag key={`blk_${blocks.length}`} className={cls}>
          {renderInline(headingText, `h_${blocks.length}`)}
        </Tag>
      );
      i += 1;
      continue;
    }

    // 5. Blockquotes (> ...)
    if (trimmed.startsWith('>')) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ''));
        i += 1;
      }
      blocks.push(
        <blockquote
          key={`blk_${blocks.length}`}
          className="my-2.5 pl-3.5 pr-3 py-2 border-l-2 border-violet-300 bg-violet-50/40 rounded-r-lg text-[13.5px] text-slate-700 leading-[1.6]"
        >
          {renderInline(quoteLines.join(' '), `bq_${blocks.length}`)}
        </blockquote>
      );
      continue;
    }

    // 6. Markdown Table
    if (line.includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const headers = splitTableRow(line);
      const alignments = parseTableAlignments(lines[i + 1]);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) {
        rows.push(splitTableRow(lines[i]));
        i += 1;
      }
      blocks.push(
        <div key={`blk_${blocks.length}`} className="my-3 overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full border-collapse text-[13px]">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                {headers.map((h, hIdx) => (
                  <th
                    key={hIdx}
                    className={`px-3.5 py-2 font-semibold text-slate-800 ${alignments[hIdx] || 'text-left'}`}
                  >
                    {renderCellContent(h, `th_${blocks.length}_${hIdx}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-slate-50/60">
                  {headers.map((_, cIdx) => (
                    <td
                      key={cIdx}
                      className={`px-3.5 py-2 text-slate-700 align-top ${alignments[cIdx] || 'text-left'}`}
                    >
                      {renderCellContent(row[cIdx] ?? '', `td_${blocks.length}_${rIdx}_${cIdx}`)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // 7. Lists (bulleted or numbered, with clean nesting support)
    const isBullet = (l) => /^\s*[-*+•]\s+/.test(l);
    const isOrdered = (l) => /^\s*\d+[.)]\s+/.test(l);
    if (isBullet(line) || isOrdered(line)) {
      const ordered = isOrdered(line);
      const items = [];
      while (i < lines.length) {
        const cur = lines[i];
        if (!cur.trim()) break;
        if (ordered && isOrdered(cur)) {
          const m = cur.match(/^(\s*)\d+[.)]\s+(.*)$/);
          items.push({ indent: m[1].length, text: m[2], nested: [] });
          i += 1;
        } else if (!ordered && isBullet(cur)) {
          const m = cur.match(/^(\s*)[-*+•]\s+(.*)$/);
          const indent = m[1].length;
          if (indent >= 2 && items.length > 0) {
            items[items.length - 1].nested.push(m[2]);
          } else {
            items.push({ indent, text: m[2], nested: [] });
          }
          i += 1;
        } else if (/^\s{2,}\S/.test(cur) && !isBullet(cur) && !isOrdered(cur) && items.length > 0) {
          items[items.length - 1].text += ' ' + cur.trim();
          i += 1;
        } else {
          break;
        }
      }
      const ListTag = ordered ? 'ol' : 'ul';
      const listCls = ordered
        ? 'list-decimal pl-5 my-2 space-y-1.5 text-[14px] text-slate-800 leading-[1.6]'
        : 'list-disc pl-5 my-2 space-y-1.5 text-[14px] text-slate-800 leading-[1.6]';
      blocks.push(
        <ListTag key={`blk_${blocks.length}`} className={listCls}>
          {items.map((item, idx) => (
            <li key={idx}>
              <span>{renderInline(item.text, `li_${blocks.length}_${idx}`)}</span>
              {item.nested.length > 0 && (
                <ul className="list-disc pl-5 mt-1 space-y-1 text-[13.5px] text-slate-700">
                  {item.nested.map((sub, sIdx) => (
                    <li key={sIdx}>{renderInline(sub, `sli_${blocks.length}_${idx}_${sIdx}`)}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ListTag>
      );
      continue;
    }

    // 8. Standard paragraph (stops cleanly before structural Markdown elements)
    const paraLines = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith('```') &&
      !lines[i].trim().startsWith('$$') &&
      !lines[i].trim().startsWith('\\[') &&
      !/^([-*_]){3,}\s*$/.test(lines[i].trim()) &&
      !/^(#{1,6})\s*\S/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith('>') &&
      !(lines[i].includes('|') && i + 1 < lines.length && isTableSeparator(lines[i + 1])) &&
      !isBullet(lines[i]) &&
      !isOrdered(lines[i])
    ) {
      paraLines.push(lines[i].trim());
      i += 1;
    }
    blocks.push(
      <p key={`blk_${blocks.length}`} className="text-[14px] text-slate-800 leading-[1.65] my-2 first:mt-0 last:mb-0">
        {renderInline(paraLines.join(' '), `p_${blocks.length}`)}
      </p>
    );
  }

  return <div className={`space-y-1 break-words ${className}`}>{blocks}</div>;
}
