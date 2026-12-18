import { RADAR_RADIUS } from './nearby.js'

// Radarn runt en markör. Den visar vad som är nära, men begränsar inga förflyttningar.
// gliding är true när markören glider till sin plats, så att ringen följer med.
function RadarRing({ x, y, gliding }) {
  return (
    <div
      data-radar
      className={`pointer-events-none absolute aspect-square -translate-1/2 overflow-hidden rounded-full border-2 border-accent bg-accent/10 ${
        gliding ? 'transition-[left,top] duration-500' : ''
      }`}
      style={{ left: `${x}%`, top: `${y}%`, width: `${RADAR_RADIUS * 2}%` }}
    >
      <div className="radar absolute inset-0" />
    </div>
  )
}

export default RadarRing
