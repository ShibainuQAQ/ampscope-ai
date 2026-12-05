const HTML_ESCAPE_MAP: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
}

const INLINE_CODE_PLACEHOLDER = '\u0000INLINECODE'

/** Escape raw text so that model output can never inject HTML. */
export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (char) => HTML_ESCAPE_MAP[char] ?? char)
}

function renderSafeLink(label: string, escapedUrl: string): string {
  const url = escapedUrl.trim()
  // Only absolute http(s) links and site-relative links are allowed.
  if (!/^(https?:\/\/|\/(?!\/))/i.test(url)) {
    return label
  }
  return `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`
}

/** Render inline Markdown (code, links, bold, italic) on already-planned text. */
function renderInline(raw: string): string {
  const codeSnippets: string[] = []
  let text = raw.replace(/`([^`\n]+)`/g, (_match, code: string) => {
    const token = `${INLINE_CODE_PLACEHOLDER}${codeSnippets.length}\u0000`
    codeSnippets.push(`<code>${escapeHtml(code)}</code>`)
    return token
  })

  text = escapeHtml(text)
  text = text.replace(
    /\[([^\]]*)\]\(([^)\s]+)\)/g,
    (_match, label: string, url: string) => renderSafeLink(label, url),
  )
  text = text.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
  text = text.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>')
  text = text.replace(/__([^_\n]+)__/g, '<strong>$1</strong>')

  return text.replace(
    new RegExp(`${INLINE_CODE_PLACEHOLDER}(\\d+)\\u0000`, 'g'),
    (_match, index: string) => codeSnippets[Number(index)] ?? '',
  )
}

function splitTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((cell) => cell.trim())
}

function isTableStart(lines: string[], index: number): boolean {
  const current = (lines[index] ?? '').trim()
  const next = (lines[index + 1] ?? '').trim()
  return current.startsWith('|') && /^\|?[\s:|-]+\|[\s:|-]*$/.test(next) && next.includes('-')
}

function isBlockStart(lines: string[], index: number): boolean {
  const trimmed = (lines[index] ?? '').trim()
  if (!trimmed) return true
  if (trimmed.startsWith('```')) return true
  if (/^#{1,6}\s+/.test(trimmed)) return true
  if (/^>\s?/.test(trimmed)) return true
  if (/^[-*+]\s+/.test(trimmed)) return true
  if (/^\d+[.)]\s+/.test(trimmed)) return true
  if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) return true
  return isTableStart(lines, index)
}

/**
 * Minimal, dependency-free Markdown renderer for AI output and reports.
 *
 * All raw text is HTML-escaped before tags are generated, and only a whitelist
 * of tags (headings, lists, tables, code, blockquote, links with http(s) or
 * site-relative URLs) is emitted, so the returned HTML is safe for `v-html`.
 */
export function renderSafeMarkdown(source: string): string {
  const normalized = (source ?? '').replace(/\r\n?/g, '\n').trim()
  if (!normalized) {
    return '<p class="markdown-empty">暂无内容。</p>'
  }

  const lines = normalized.split('\n')
  const output: string[] = []
  let index = 0

  while (index < lines.length) {
    const trimmed = (lines[index] ?? '').trim()
    if (!trimmed) {
      index += 1
      continue
    }

    if (trimmed.startsWith('```')) {
      const language = trimmed.slice(3).trim()
      const codeLines: string[] = []
      index += 1
      while (index < lines.length && !(lines[index] ?? '').trim().startsWith('```')) {
        codeLines.push(lines[index] ?? '')
        index += 1
      }
      if (index < lines.length) index += 1
      const languageClass = language ? ` class="language-${escapeHtml(language)}"` : ''
      output.push(
        `<pre><code${languageClass}>${escapeHtml(codeLines.join('\n'))}</code></pre>`,
      )
      continue
    }

    if (isTableStart(lines, index)) {
      const header = splitTableRow(lines[index] ?? '')
      index += 2
      const rows: string[][] = []
      while (index < lines.length && (lines[index] ?? '').trim().startsWith('|')) {
        rows.push(splitTableRow(lines[index] ?? ''))
        index += 1
      }
      const headHtml = header.map((cell) => `<th>${renderInline(cell)}</th>`).join('')
      const bodyHtml = rows
        .map(
          (row) =>
            `<tr>${row.map((cell) => `<td>${renderInline(cell)}</td>`).join('')}</tr>`,
        )
        .join('')
      output.push(`<table><thead><tr>${headHtml}</tr></thead><tbody>${bodyHtml}</tbody></table>`)
      continue
    }

    const heading = /^(#{1,6})\s+(.*)$/.exec(trimmed)
    if (heading) {
      const level = heading[1]?.length ?? 1
      output.push(`<h${level}>${renderInline(heading[2] ?? '')}</h${level}>`)
      index += 1
      continue
    }

    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      output.push('<hr>')
      index += 1
      continue
    }

    if (trimmed.startsWith('>')) {
      const quoteLines: string[] = []
      while (index < lines.length && (lines[index] ?? '').trim().startsWith('>')) {
        quoteLines.push(renderInline((lines[index] ?? '').trim().replace(/^>\s?/, '')))
        index += 1
      }
      output.push(`<blockquote>${quoteLines.join('<br>')}</blockquote>`)
      continue
    }

    if (/^[-*+]\s+/.test(trimmed)) {
      const items: string[] = []
      while (index < lines.length && /^[-*+]\s+/.test((lines[index] ?? '').trim())) {
        items.push(
          `<li>${renderInline((lines[index] ?? '').trim().replace(/^[-*+]\s+/, ''))}</li>`,
        )
        index += 1
      }
      output.push(`<ul>${items.join('')}</ul>`)
      continue
    }

    if (/^\d+[.)]\s+/.test(trimmed)) {
      const items: string[] = []
      while (index < lines.length && /^\d+[.)]\s+/.test((lines[index] ?? '').trim())) {
        items.push(
          `<li>${renderInline((lines[index] ?? '').trim().replace(/^\d+[.)]\s+/, ''))}</li>`,
        )
        index += 1
      }
      output.push(`<ol>${items.join('')}</ol>`)
      continue
    }

    const paragraph: string[] = []
    while (index < lines.length && !isBlockStart(lines, index)) {
      paragraph.push(renderInline((lines[index] ?? '').trim()))
      index += 1
    }
    if (paragraph.length > 0) {
      output.push(`<p>${paragraph.join('<br>')}</p>`)
    } else {
      index += 1
    }
  }

  return output.join('\n')
}
