// agy: Taktiskt ritlager ovanpå kartan (under markörerna).
// Renderar skarpa vektorformer (pil, spärrlinje, område, kryss) i procentkoordinater (0–100 %)
// med proportionell viewBox så pilar, cirklar och kryss aldrig dras ut på avlånga kartor.
// Etiketter ritas i HTML-skyltar i samma stil som aktörsmarkörerna för skarp läsbarhet.

const HALO = 'rgba(10, 16, 24, 0.8)'

function toView(x, y, width) {
  return [(x / 100) * width, y]
}

// Beräknar en ren triangelspets vid (x2, y2) pekande från (x1, y1), samt en något indragen
// slutpunkt för skaftet så linjen inte sticker ut genom pilspetsen.
function arrowGeometry(x1, y1, x2, y2) {
  const dx = x2 - x1
  const dy = y2 - y1
  const length = Math.hypot(dx, dy)
  if (length < 0.8) return null
  const ux = dx / length
  const uy = dy / length
  const headLen = Math.min(4.2, length * 0.45)
  const headHalf = headLen * 0.58
  const bx = x2 - ux * headLen
  const by = y2 - uy * headLen
  const px = -uy * headHalf
  const py = ux * headHalf
  return {
    shaftEnd: [x2 - ux * (headLen * 0.72), y2 - uy * (headLen * 0.72)],
    points: `${x2},${y2} ${bx + px},${by + py} ${bx - px},${by - py}`,
  }
}

// Två små tvärstreck i ändarna på en spärrlinje, så den ser ut som en taktisk avspärrning.
function endTicks(x1, y1, x2, y2) {
  const dx = x2 - x1
  const dy = y2 - y1
  const length = Math.hypot(dx, dy)
  if (length < 0.8) return null
  const px = (-dy / length) * 2.1
  const py = (dx / length) * 2.1
  return {
    a: [x1 - px, y1 - py, x1 + px, y1 + py],
    b: [x2 - px, y2 - py, x2 + px, y2 + py],
  }
}

// Var etikettens lilla skylt placeras i procent (0–100 %).
function labelPosition(item, aspectRatio) {
  if (item.kind === 'cross') {
    return { x: item.x1, y: Math.min(95, item.y1 + 5) }
  }
  if (item.kind === 'circle') {
    const r = Math.hypot((item.x2 - item.x1) * aspectRatio, item.y2 - item.y1)
    return { x: item.x1, y: Math.max(5, item.y1 - r - 2.8) }
  }
  return { x: (item.x1 + item.x2) / 2, y: (item.y1 + item.y2) / 2 }
}

function AnnotationShape({ item, width, preview = false, erasable = false, onDelete }) {
  const [x1, y1] = toView(item.x1, item.y1, width)
  const [x2, y2] = toView(item.x2, item.y2, width)
  const interactive = erasable && !preview && Boolean(onDelete)
  const groupProps = interactive
    ? {
        className: 'pointer-events-auto cursor-pointer opacity-95 hover:opacity-100',
        onClick: (event) => {
          event.stopPropagation()
          onDelete(item.id)
        },
        role: 'button',
        tabIndex: 0,
        'aria-label': `Ta bort ritning${item.label ? `: ${item.label}` : ''}`,
        onKeyDown: (event) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault()
            onDelete(item.id)
          }
        },
      }
    : {}

  const opacity = preview ? 0.78 : 1

  if (item.kind === 'arrow') {
    const geom = arrowGeometry(x1, y1, x2, y2)
    if (!geom) return null
    const [sx, sy] = geom.shaftEnd
    return (
      <g opacity={opacity} {...groupProps}>
        {interactive && <title>Klicka för att ta bort</title>}
        {interactive && (
          <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth={7} />
        )}
        <line
          x1={x1}
          y1={y1}
          x2={sx}
          y2={sy}
          stroke={HALO}
          strokeWidth={1.9}
          strokeLinecap="round"
        />
        <polygon points={geom.points} fill={HALO} stroke={HALO} strokeWidth={0.9} strokeLinejoin="round" />
        <line
          x1={x1}
          y1={y1}
          x2={sx}
          y2={sy}
          stroke={item.color}
          strokeWidth={1.0}
          strokeLinecap="round"
        />
        <polygon points={geom.points} fill={item.color} />
      </g>
    )
  }

  if (item.kind === 'line') {
    const ticks = endTicks(x1, y1, x2, y2)
    if (!ticks) return null
    return (
      <g opacity={opacity} {...groupProps}>
        {interactive && <title>Klicka för att ta bort</title>}
        {interactive && (
          <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth={7} />
        )}
        <line
          x1={x1}
          y1={y1}
          x2={x2}
          y2={y2}
          stroke={HALO}
          strokeWidth={1.9}
          strokeDasharray="3.0 2.0"
          strokeLinecap="butt"
        />
        <line
          x1={x1}
          y1={y1}
          x2={x2}
          y2={y2}
          stroke={item.color}
          strokeWidth={1.0}
          strokeDasharray="3.0 2.0"
          strokeLinecap="butt"
        />
        <line
          x1={ticks.a[0]}
          y1={ticks.a[1]}
          x2={ticks.a[2]}
          y2={ticks.a[3]}
          stroke={item.color}
          strokeWidth={1.0}
          strokeLinecap="round"
        />
        <line
          x1={ticks.b[0]}
          y1={ticks.b[1]}
          x2={ticks.b[2]}
          y2={ticks.b[3]}
          stroke={item.color}
          strokeWidth={1.0}
          strokeLinecap="round"
        />
      </g>
    )
  }

  if (item.kind === 'circle') {
    const r = Math.hypot(x2 - x1, y2 - y1)
    if (r < 1) return null
    return (
      <g opacity={opacity} {...groupProps}>
        {interactive && <title>Klicka för att ta bort</title>}
        <circle cx={x1} cy={y1} r={r} fill={item.color} fillOpacity={0.14} stroke={HALO} strokeWidth={1.7} />
        <circle
          cx={x1}
          cy={y1}
          r={r}
          fill="none"
          stroke={item.color}
          strokeWidth={0.95}
          strokeDasharray="2.8 1.8"
        />
      </g>
    )
  }

  // 'cross': skarp taktisk punktmarkering (✕)
  const s = 2.0
  return (
    <g opacity={opacity} {...groupProps}>
      {interactive && <title>Klicka för att ta bort</title>}
      {interactive && <circle cx={x1} cy={y1} r={5} fill="transparent" />}
      <line x1={x1 - s} y1={y1 - s} x2={x1 + s} y2={y1 + s} stroke={HALO} strokeWidth={2.1} strokeLinecap="round" />
      <line x1={x1 + s} y1={y1 - s} x2={x1 - s} y2={y1 + s} stroke={HALO} strokeWidth={2.1} strokeLinecap="round" />
      <line x1={x1 - s} y1={y1 - s} x2={x1 + s} y2={y1 + s} stroke={item.color} strokeWidth={1.1} strokeLinecap="round" />
      <line x1={x1 + s} y1={y1 - s} x2={x1 - s} y2={y1 + s} stroke={item.color} strokeWidth={1.1} strokeLinecap="round" />
    </g>
  )
}

function MapAnnotations({ annotations = [], draft = null, aspectRatio = 1.6, erasable = false, onDelete }) {
  const width = Math.max(40, Math.round(100 * aspectRatio))
  const items = draft ? [...annotations, { ...draft, id: 'draft' }] : annotations
  if (items.length === 0) return null

  return (
    <>
      <svg
        viewBox={`0 0 ${width} 100`}
        preserveAspectRatio="none"
        aria-hidden={!erasable}
        className="pointer-events-none absolute inset-0 size-full"
      >
        {annotations.map((item) => (
          <AnnotationShape
            key={item.id}
            item={item}
            width={width}
            erasable={erasable}
            onDelete={onDelete}
          />
        ))}
        {draft && <AnnotationShape item={draft} width={width} preview />}
      </svg>

      {/* Etiketter ritas som skarpa HTML-skyltar så texten aldrig dras ut av kartans proportioner. */}
      {items
        .filter((item) => item.label)
        .map((item) => {
          const pos = labelPosition(item, aspectRatio)
          const isDraft = item.id === 'draft'
          return (
            <span
              key={`label-${item.id}`}
              style={{
                left: `${pos.x}%`,
                top: `${pos.y}%`,
                borderColor: item.color,
              }}
              onClick={
                erasable && !isDraft && onDelete
                  ? (event) => {
                      event.stopPropagation()
                      onDelete(item.id)
                    }
                  : undefined
              }
              title={erasable && !isDraft ? 'Klicka för att ta bort' : undefined}
              className={`annotation-label absolute -translate-x-1/2 -translate-y-1/2 border bg-night/90 px-1.5 py-0.5 font-mono text-[10px] leading-tight whitespace-nowrap text-ink shadow-sm @[460px]:text-[11px] ${
                erasable && !isDraft ? 'cursor-pointer hover:bg-red-950/80' : 'pointer-events-none'
              } ${isDraft ? 'opacity-75' : ''}`}
            >
              {item.label}
            </span>
          )
        })}
    </>
  )
}

export default MapAnnotations
