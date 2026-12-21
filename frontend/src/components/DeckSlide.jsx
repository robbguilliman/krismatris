import DeckChart from './DeckChart.jsx'
import DeckMap from './DeckMap.jsx'
import { SOURCES } from './deckSources.jsx'

// En bild ur bildleken, alltid 1280 x 720 punkter som i PowerPoint. Den som visar bilden skalar den.
// slide kommer från servern. number och count är bildens nummer och antalet bilder.
function DeckSlide({ slide, number, count }) {
  const { color, icon } = SOURCES[slide.source]
  const isFirst = slide.kind === 'title' || slide.kind === 'divider' // stor rubrik mitt på
  const hasFigure = slide.blocks.some(
    ({ type }) => type === 'table' || type === 'chart' || type === 'map',
  )

  return (
    <article
      className="relative flex h-[720px] w-[1280px] flex-col overflow-hidden border-l-[12px] bg-night pr-[60px] pl-[48px] text-ink"
      style={{ borderColor: color }}
    >
      <header className="flex h-[112px] shrink-0 items-center justify-between gap-8">
        <h2 className="min-w-0 font-mono text-[32px] font-bold wrap-anywhere">
          {!isFirst && slide.title}
        </h2>
        <p
          className="flex shrink-0 items-center gap-2.5 font-mono text-[19px] font-bold"
          style={{ color }}
        >
          <svg
            viewBox="0 0 24 24"
            className="size-6"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            aria-hidden="true"
          >
            {icon}
          </svg>
          {slide.label}
        </p>
      </header>
      <div className={`min-h-0 flex-1 ${hasFigure ? 'text-[21px]' : 'text-[29px]'} leading-[1.35]`}>
        {isFirst && (
          <h2 className="mt-[90px] mb-5 font-mono text-[44px] leading-tight font-bold wrap-anywhere">
            {slide.title}
          </h2>
        )}
        {slide.blocks.map((block, index) => (
          <DeckBlock key={index} block={block} />
        ))}
      </div>
      <footer className="flex h-[58px] shrink-0 items-center justify-between text-[16px] text-muted">
        <span>{slide.footer}</span>
        <span className="font-mono">
          {number} / {count}
        </span>
      </footer>
    </article>
  )
}

function DeckBlock({ block }) {
  if (block.type === 'map') return <DeckMap block={block} />
  if (block.type === 'chart') return <DeckChart block={block} />
  if (block.type === 'table') return <DeckTable block={block} />
  if (block.type === 'list') {
    return (
      <ul className="mt-4 list-disc space-y-1 pl-6">
        {block.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    )
  }
  return <p className="mb-4 wrap-anywhere whitespace-pre-line">{block.text}</p>
}

function DeckTable({ block }) {
  return (
    <table className="w-full table-fixed text-left leading-[29px]">
      <colgroup>
        {block.widths.map((width, index) => (
          <col key={index} style={{ width: `${width}%` }} />
        ))}
      </colgroup>
      <thead>
        <tr className="bg-line font-mono text-[17px]">
          {block.columns.map((name) => (
            <th key={name} scope="col" className="px-3 py-1.5 font-normal">
              {name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {block.rows.map((cells, row) => (
          <tr key={row} className="align-top odd:bg-panel">
            {cells.map((text, column) => (
              <td key={column} className="px-3 py-2 wrap-anywhere whitespace-pre-line">
                {column === block.color_column && block.colors[row] && (
                  <span
                    className="mr-2 inline-block size-3.5"
                    style={{ backgroundColor: block.colors[row] }}
                  />
                )}
                {text}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default DeckSlide
