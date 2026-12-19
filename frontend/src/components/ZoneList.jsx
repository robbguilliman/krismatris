import { useState } from 'react'
import Button from './Button.jsx'
import { zoneHint } from './zoneAt.js'

// Vad varje plats är bra för. Listan är stängd tills man klickar på knappen.
// active är zonen som en markör just nu dras över.
function ZoneList({ zones, active }) {
  const [open, setOpen] = useState(false)
  const described = zones.some((zone) => zone.supports)
  const isBlank = zones.length > 6 // tomt rutnät eller hexagonnät, där listan bara vore A1, B1, C1 …

  return (
    <div className="space-y-2 border-t border-line px-4 py-3 text-sm">
      <p>
        Rätt plats är ett konkret argument. Kartan ger inga automatiska plus, spelledaren bedömer.
      </p>
      {!isBlank && (
        <Button secondary type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
          Zoner {open ? '▴' : '▾'}
        </Button>
      )}
      {!described && (
        <p className="text-muted">
          Platserna på den här kartan har ingen färdig betydelse. Motivera själva varför platsen
          spelar roll.
        </p>
      )}
      {open && (
        <ul>
          {zones.map((zone) => (
            <li
              key={zone.name}
              className={`px-2 py-0.5 ${zone === active ? 'bg-accent text-night' : 'text-muted'}`}
            >
              <span className="font-mono font-bold">
                {zone.name}
                {zone.supports && ':'}
              </span>{' '}
              {zoneHint(zone)}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default ZoneList
