// Aktörernas färger i exempelscenariot. left och top är procent av radarns storlek.
const DOTS = [
  { color: '#3b82f6', left: 33, top: 28 },
  { color: '#eab308', left: 68, top: 42 },
  { color: '#22c55e', left: 46, top: 69 },
  { color: '#ef4444', left: 78, top: 74 },
]

// Ren utsmyckning. Svepet döljs om datorn är inställd på mindre rörelse, resten står still.
function BriefingRadar() {
  return (
    <div
      role="img"
      aria-label="Radar med fyra aktörer"
      className="relative aspect-square w-full max-w-72 overflow-hidden rounded-full border border-line bg-accent/5"
    >
      <div className="absolute inset-[17%] rounded-full border border-line" />
      <div className="absolute inset-[33%] rounded-full border border-line" />
      <div className="absolute inset-y-0 left-1/2 w-px bg-line" />
      <div className="absolute inset-x-0 top-1/2 h-px bg-line" />
      <div className="radar absolute inset-0" />
      {DOTS.map(({ color, left, top }) => (
        <span
          key={color}
          className="absolute size-3.5 -translate-1/2 rounded-full"
          style={{
            left: `${left}%`,
            top: `${top}%`,
            backgroundColor: color,
            boxShadow: `0 0 12px ${color}`,
          }}
        />
      ))}
    </div>
  )
}

export default BriefingRadar
