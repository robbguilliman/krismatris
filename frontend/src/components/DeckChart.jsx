import { SERIES, placeLabels } from './chartSeries.js'

const LEFT = 40
const RIGHT = 800 // till höger om linjerna står namnen
const TOP = 15
const BOTTOM = 345

// Linjediagrammet på en bild. block är ett ChartBlock från servern. Siffrorna står i listan under.
function DeckChart({ block }) {
  const step = (RIGHT - LEFT) / Math.max(block.categories.length - 1, 1)
  const x = (index) => LEFT + index * step
  const y = (value) => BOTTOM - ((value - block.min) / (block.max - block.min)) * (BOTTOM - TOP)
  const lines = []
  for (let value = block.min; value <= block.max; value += 2) lines.push(value)
  const labels = placeLabels(
    block.series.map(({ values }) => y(values.at(-1))),
    BOTTOM,
    28,
  )

  return (
    <svg viewBox="0 0 1160 385" role="img" aria-label="Indikatorernas värde efter varje drag" className="w-full">
      {lines.map((value) => (
        <g key={value}>
          <line x1={LEFT} x2={RIGHT} y1={y(value)} y2={y(value)} className="stroke-line" />
          <text x={LEFT - 10} y={y(value) + 6} textAnchor="end" className="fill-muted text-[18px]">
            {value}
          </text>
        </g>
      ))}
      {block.categories.map((name, index) => (
        <text
          key={name}
          x={x(index)}
          y={BOTTOM + 32}
          textAnchor="middle"
          className="fill-muted text-[18px]"
        >
          {block.categories.length > 8 ? name.replace('Drag ', '') : name}
        </text>
      ))}
      {block.series.map(({ name, values }, index) => {
        const { color, dash } = SERIES[index]
        return (
          <g key={name}>
            <polyline
              points={values.map((value, i) => `${x(i)},${y(value)}`).join(' ')}
              fill="none"
              stroke={color}
              strokeWidth="4"
              strokeDasharray={dash}
            />
            {values.map((value, i) => (
              <circle key={block.categories[i]} cx={x(i)} cy={y(value)} r="7" fill={color} />
            ))}
            <line
              x1={x(values.length - 1) + 10}
              x2={RIGHT + 24}
              y1={y(values.at(-1))}
              y2={labels[index].y}
              stroke={color}
            />
            <text x={RIGHT + 30} y={labels[index].y + 7} className="fill-ink text-[20px]">
              {name} {values.at(-1)}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

export default DeckChart
