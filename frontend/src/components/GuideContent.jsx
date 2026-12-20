// agy
import { Fragment } from 'react'

// Enkel Markdown-visning utan externa bibliotek, så att säkerhetspolicyn (CSP) alltid hålls.
// Stöder rubriker, stycken, listor, tabeller, citat, skiljelinjer samt fetstil, kursiv och kod.
const INLINE = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g

function renderInline(text) {
  return text.split(INLINE).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={index} className="font-semibold text-ink print:text-black">
          {part.slice(2, -2)}
        </strong>
      )
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return <em key={index}>{part.slice(1, -1)}</em>
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={index}
          className="border border-line bg-night px-1.5 py-0.5 font-mono text-[0.9em] print:border-gray-300 print:bg-gray-100"
        >
          {part.slice(1, -1)}
        </code>
      )
    }
    return <Fragment key={index}>{part}</Fragment>
  })
}

function splitRow(line) {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((cell) => cell.trim())
}

function isSeparator(line) {
  return /^\|?[\s:-]+(\|[\s:-]+)+\|?$/.test(line.trim())
}

function parseBlocks(markdown) {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n')
  const blocks = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i]
    const trimmed = line.trim()

    if (!trimmed) {
      i += 1
      continue
    }

    if (trimmed === '---') {
      blocks.push({ type: 'hr' })
      i += 1
      continue
    }

    const heading = trimmed.match(/^(#{1,3})\s+(.*)$/)
    if (heading) {
      blocks.push({ type: 'heading', level: heading[1].length, text: heading[2] })
      i += 1
      continue
    }

    if (trimmed.startsWith('> ')) {
      const quoteLines = []
      while (i < lines.length && lines[i].trim().startsWith('> ')) {
        quoteLines.push(lines[i].trim().slice(2))
        i += 1
      }
      blocks.push({ type: 'quote', text: quoteLines.join(' ') })
      continue
    }

    if (trimmed.startsWith('|') && i + 1 < lines.length && isSeparator(lines[i + 1])) {
      const header = splitRow(line)
      i += 2
      const rows = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(splitRow(lines[i]))
        i += 1
      }
      blocks.push({ type: 'table', header, rows })
      continue
    }

    if (trimmed.startsWith('- ')) {
      const items = []
      while (i < lines.length && lines[i].trim().startsWith('- ')) {
        items.push(lines[i].trim().slice(2))
        i += 1
      }
      blocks.push({ type: 'ul', items })
      continue
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const items = []
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ''))
        i += 1
      }
      blocks.push({ type: 'ol', items })
      continue
    }

    const paragraph = []
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      lines[i].trim() !== '---' &&
      !/^#{1,3}\s+/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith('> ') &&
      !lines[i].trim().startsWith('- ') &&
      !/^\d+\.\s+/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith('|')
    ) {
      paragraph.push(lines[i].trim())
      i += 1
    }
    blocks.push({ type: 'p', text: paragraph.join(' ') })
  }

  return blocks
}

function GuideContent({ markdown, compact = false }) {
  const blocks = parseBlocks(markdown)

  return (
    <div className={compact ? 'space-y-3 text-sm leading-relaxed' : 'space-y-4 leading-relaxed'}>
      {blocks.map((block, index) => {
        if (block.type === 'hr') {
          return <hr key={index} className="my-6 border-line print:my-3 print:border-gray-300" />
        }
        if (block.type === 'heading') {
          if (block.level === 1) {
            return (
              <h1
                key={index}
                className={
                  compact
                    ? 'font-mono text-xl font-bold'
                    : 'pt-2 font-mono text-2xl font-bold text-accent sm:text-3xl print:text-xl print:text-black'
                }
              >
                {renderInline(block.text)}
              </h1>
            )
          }
          if (block.level === 2) {
            return (
              <h2
                key={index}
                className={
                  compact
                    ? 'border-b border-gray-300 pt-2 pb-1 font-mono text-base font-bold'
                    : 'border-b border-line pt-4 pb-1 font-mono text-xl font-bold text-ink print:border-gray-300 print:pt-2 print:text-base print:text-black'
                }
              >
                {renderInline(block.text)}
              </h2>
            )
          }
          return (
            <h3
              key={index}
              className="pt-2 font-mono text-lg font-bold text-accent print:text-sm print:text-black"
            >
              {renderInline(block.text)}
            </h3>
          )
        }
        if (block.type === 'quote') {
          return (
            <blockquote
              key={index}
              className="border-l-4 border-accent bg-panel/70 px-4 py-3 text-ink print:border-gray-700 print:bg-gray-50 print:text-black"
            >
              {renderInline(block.text)}
            </blockquote>
          )
        }
        if (block.type === 'table') {
          return (
            <div key={index} className="overflow-x-auto">
              <table className="w-full border-collapse border border-line text-left text-sm print:border-gray-400">
                <thead>
                  <tr className="bg-panel print:bg-gray-100">
                    {block.header.map((cell, cellIndex) => (
                      <th
                        key={cellIndex}
                        className="border border-line px-3 py-2 font-mono font-bold text-accent print:border-gray-400 print:text-black"
                      >
                        {renderInline(cell)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {block.rows.map((row, rowIndex) => (
                    <tr key={rowIndex}>
                      {row.map((cell, cellIndex) => (
                        <td
                          key={cellIndex}
                          className="border border-line px-3 py-2 align-top print:border-gray-400"
                        >
                          {renderInline(cell)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
        if (block.type === 'ul') {
          return (
            <ul key={index} className="list-disc space-y-1.5 pl-6">
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInline(item)}</li>
              ))}
            </ul>
          )
        }
        if (block.type === 'ol') {
          return (
            <ol key={index} className="list-decimal space-y-1.5 pl-6">
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInline(item)}</li>
              ))}
            </ol>
          )
        }
        return (
          <p key={index} className={compact ? '' : 'text-ink/95 print:text-black'}>
            {renderInline(block.text)}
          </p>
        )
      })}
    </div>
  )
}

export default GuideContent
