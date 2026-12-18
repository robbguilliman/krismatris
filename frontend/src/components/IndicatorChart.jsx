import { useState } from 'react'

// En färg och en streckning per indikator, alltid i samma ordning. Färgerna är skilda från
// aktörernas och från bra/dåligt, och går att skilja åt för färgblinda.
const SERIES = [
  { color: '#9085e9', dash: undefined },
  { color: '#dd7a30', dash: '12 7' },
  { color: '#d55181', dash: '3 7' },
]

const WIDTH = 1000
const HEIGHT = 380
const LEFT = 50
const RIGHT = 690 // till höger om linjerna står namnen
const TOP = 20
const BOTTOM = 330
const LABEL_GAP = 26

const turnName = (turn) => (turn === 0 ? 'Start' : `Drag ${turn}`)

// Namnen till höger. Slutar två linjer nära varandra flyttas namnen isär.
function placeLabels(ends) {
  const placed = ends.map((y, index) => ({ y, index })).sort((a, b) => a.y - b.y)
  for (let i = 1; i < placed.length; i++) {
    placed[i].y = Math.max(placed[i].y, placed[i - 1].y + LABEL_GAP)
  }
  const overflow = Math.max(0, placed.at(-1).y - BOTTOM)
  return placed
    .map((label) => ({ ...label, y: label.y - overflow }))
    .sort((a, b) => a.index - b.index)
}

// Linjediagram med värdet vid start och efter varje drag. indicators kommer från rapporten.
// Alla indikatorer har skalan 0 till 10. Tabellen under visar samma siffror.
function IndicatorChart({ indicators }) {
  const [active, setActive] = useState(null) // draget som pekaren är över
  const turns = indicators[0].values.map((point) => point.turn)
  const { min_value: min, max_value: max } = indicators[0]
  const step = (RIGHT - LEFT) / Math.max(turns.length - 1, 1)
  const x = (turn) => LEFT + turn * step
  const y = (value) => BOTTOM - ((value - min) / (max - min)) * (BOTTOM - TOP)
  const labels = placeLabels(indicators.map((indicator) => y(indicator.value)))

  return (
    <div>
      <div className="relative overflow-x-auto">
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label="Indikatorernas värde efter varje drag. Siffrorna står i tabellen under."
          className="w-full min-w-2xl"
          onPointerLeave={() => setActive(null)}
        >
          {[0, 2, 4, 6, 8, 10].map((value) => (
            <g key={value}>
              <line x1={LEFT} x2={RIGHT} y1={y(value)} y2={y(value)} className="stroke-line" />
              <text x={LEFT - 12} y={y(value) + 6} textAnchor="end" className="fill-muted text-base">
                {value}
              </text>
            </g>
          ))}
          {turns.map((turn) => (
            <text
              key={turn}
              x={x(turn)}
              y={BOTTOM + 32}
              textAnchor="middle"
              className="fill-muted text-base"
            >
              {turns.length > 8 && turn > 0 ? turn : turnName(turn)}
            </text>
          ))}
          {active !== null && (
            <line x1={x(active)} x2={x(active)} y1={TOP} y2={BOTTOM} className="stroke-ink" />
          )}
          {indicators.map((indicator, index) => {
            const { color, dash } = SERIES[index]
            return (
              <g key={indicator.id}>
                <polyline
                  points={indicator.values.map((p) => `${x(p.turn)},${y(p.value)}`).join(' ')}
                  fill="none"
                  stroke={color}
                  strokeWidth="3"
                  strokeDasharray={dash}
                  strokeLinejoin="round"
                />
                {indicator.values.map((p) => (
                  <circle
                    key={p.turn}
                    cx={x(p.turn)}
                    cy={y(p.value)}
                    r={active === p.turn ? 8 : 6}
                    fill={color}
                    className="stroke-panel"
                    strokeWidth="2"
                  />
                ))}
                <line
                  x1={x(turns.at(-1)) + 10}
                  x2={RIGHT + 18}
                  y1={y(indicator.value)}
                  y2={labels[index].y}
                  stroke={color}
                />
                <text x={RIGHT + 24} y={labels[index].y + 6} className="fill-ink text-base">
                  {indicator.name} {indicator.value}
                </text>
              </g>
            )
          })}
          {turns.map((turn) => (
            <rect
              key={turn}
              data-turn={turn}
              x={x(turn) - step / 2}
              y={0}
              width={step}
              height={HEIGHT}
              fill="transparent"
              onPointerEnter={() => setActive(turn)}
              onPointerDown={() => setActive(turn)}
            />
          ))}
        </svg>
        {active !== null && (
          <div
            className="pointer-events-none absolute top-2 z-10 border border-accent bg-night px-3 py-2 text-sm whitespace-nowrap"
            style={
              x(active) > RIGHT / 2
                ? { right: `${100 - (x(active) / WIDTH) * 100 + 2}%` }
                : { left: `${(x(active) / WIDTH) * 100 + 2}%` }
            }
          >
            <p className="font-mono font-bold">{turnName(active)}</p>
            {indicators.map((indicator, index) => (
              <p key={indicator.id}>
                <Key index={index} /> {indicator.name}{' '}
                <strong>{indicator.values[active].value}</strong>
              </p>
            ))}
          </div>
        )}
      </div>
      <div className="mt-4 overflow-x-auto">
        <table className="text-left">
          <thead>
            <tr className="font-mono text-sm text-muted">
              <th scope="col" className="pr-6 pb-1 font-normal">
                Indikator
              </th>
              {turns.map((turn) => (
                <th key={turn} scope="col" className="px-3 pb-1 font-normal whitespace-nowrap">
                  {turnName(turn)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {indicators.map((indicator, index) => (
              <tr key={indicator.id} className="border-t border-line">
                <th scope="row" className="py-1 pr-6 font-normal">
                  <Key index={index} /> {indicator.name}{' '}
                  <span className="text-sm text-muted">
                    ({indicator.higher_is_better ? 'högt är bra' : 'högt är dåligt'})
                  </span>
                </th>
                {indicator.values.map((point) => (
                  <td key={point.turn} className="px-3 font-mono tabular-nums">
                    {point.value}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// En bit av linjen, som teckenförklaring.
function Key({ index }) {
  return (
    <svg viewBox="0 0 36 10" aria-hidden="true" className="inline h-2.5 w-9">
      <line
        x1="1"
        x2="35"
        y1="5"
        y2="5"
        stroke={SERIES[index].color}
        strokeWidth="3"
        strokeDasharray={SERIES[index].dash}
      />
    </svg>
  )
}

export default IndicatorChart
