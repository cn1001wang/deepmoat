const escapeHtml = (value: string) => value
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;')
  .replace(/'/g, '&#039;')

function safeUrl(value: string) {
  const url = value.trim()
  return /^(https?:|mailto:|#|\/)/i.test(url) ? url : '#'
}

function inlineMarkdown(value: string) {
  return escapeHtml(value)
    .replace(/!\[([^\]]*)\]\(([^\s)]+)(?:\s+"[^"]*")?\)/g, (_match, alt, url) => `<img src="${safeUrl(url)}" alt="${alt}" loading="lazy">`)
    .replace(/\[([^\]]+)\]\(([^\s)]+)(?:\s+"[^"]*")?\)/g, (_match, label, url) => `<a href="${safeUrl(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/__(.+?)__/g, '<strong>$1</strong>')
    .replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, '<em>$1</em>')
}

function renderTable(lines: string[]) {
  const cells = (line: string) => line.replace(/^\||\|$/g, '').split('|').map(cell => `<td>${inlineMarkdown(cell.trim())}</td>`)
  const [header, , ...body] = lines
  const headCells = cells(header).map(cell => cell.replace(/^<td>/, '<th>').replace(/<\/td>$/, '</th>'))
  return `<div class="table-scroll"><table><thead><tr>${headCells.join('')}</tr></thead><tbody>${body.map(line => `<tr>${cells(line).join('')}</tr>`).join('')}</tbody></table></div>`
}

export function renderMarkdown(source: string) {
  const lines = source.replace(/\r\n?/g, '\n').split('\n')
  const output: string[] = []
  let index = 0
  let paragraph: string[] = []
  let listType = ''
  const closeParagraph = () => {
    if (paragraph.length) output.push(`<p>${inlineMarkdown(paragraph.join(' '))}</p>`)
    paragraph = []
  }
  const closeList = () => {
    if (listType) output.push(`</${listType}>`)
    listType = ''
  }

  while (index < lines.length) {
    const raw = lines[index]
    const line = raw.trim()
    if (/^```/.test(line)) {
      closeParagraph(); closeList()
      const language = line.slice(3).trim().replace(/[^\w-]/g, '')
      const code: string[] = []
      for (index++; index < lines.length && !/^```/.test(lines[index].trim()); index++) code.push(lines[index])
      output.push(`<pre><code${language ? ` class="language-${language}"` : ''}>${escapeHtml(code.join('\n'))}</code></pre>`)
    } else if (/^#{1,6}\s+/.test(line)) {
      closeParagraph(); closeList()
      const match = line.match(/^(#{1,6})\s+(.+)$/)!
      output.push(`<h${match[1].length}>${inlineMarkdown(match[2])}</h${match[1].length}>`)
    } else if (index + 1 < lines.length && line.includes('|') && /^\|?\s*:?-{3,}/.test(lines[index + 1].trim())) {
      closeParagraph(); closeList()
      const table = [line, lines[++index].trim()]
      while (index + 1 < lines.length && lines[index + 1].includes('|') && lines[index + 1].trim()) table.push(lines[++index].trim())
      output.push(renderTable(table))
    } else if (/^[-*_]{3,}$/.test(line)) {
      closeParagraph(); closeList(); output.push('<hr>')
    } else if (/^>\s?/.test(line)) {
      closeParagraph(); closeList(); output.push(`<blockquote>${inlineMarkdown(line.replace(/^>\s?/, ''))}</blockquote>`)
    } else if (/^[-+*]\s+/.test(line) || /^\d+[.)]\s+/.test(line)) {
      closeParagraph()
      const nextType = /^\d/.test(line) ? 'ol' : 'ul'
      if (listType !== nextType) { closeList(); output.push(`<${nextType}>`); listType = nextType }
      output.push(`<li>${inlineMarkdown(line.replace(/^(?:[-+*]|\d+[.)])\s+/, ''))}</li>`)
    } else if (!line) {
      closeParagraph(); closeList()
    } else {
      closeList(); paragraph.push(line)
    }
    index++
  }
  closeParagraph(); closeList()
  return output.join('')
}

export function sanitizeHtml(source: string) {
  const document = new DOMParser().parseFromString(source, 'text/html')
  document.querySelectorAll('script,style,iframe,object,embed,form,link,meta,base').forEach(node => node.remove())
  document.querySelectorAll('*').forEach((element) => {
    for (const attribute of Array.from(element.attributes)) {
      const name = attribute.name.toLowerCase()
      if (name.startsWith('on') || name === 'style' || name === 'srcdoc') element.removeAttribute(attribute.name)
      if ((name === 'href' || name === 'src') && safeUrl(attribute.value) === '#') element.setAttribute(attribute.name, '#')
    }
    if (element.tagName === 'A') {
      element.setAttribute('target', '_blank')
      element.setAttribute('rel', 'noopener noreferrer')
    }
  })
  return document.body.innerHTML
}

export function renderReport(source: string, format: 'markdown' | 'html') {
  return format === 'html' ? sanitizeHtml(source) : renderMarkdown(source)
}
