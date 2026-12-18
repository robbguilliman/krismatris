import { useState } from 'react'
import IslandSvg from './IslandSvg.jsx'
import Token from './Token.jsx'

// Kartan visar läget. Flytta: klicka på en markör och sedan på kartan.
// Utan onMoveToken går kartan bara att läsa (i efterhandsanalysen).
function Map({ tokens, actors, onMoveToken }) {
  const [selectedId, setSelectedId] = useState(null)
  const selected = tokens.find((token) => token.id === selectedId)

  function handleMapClick(event) {
    if (!selected) return
    // Räkna om klicket från pixlar till procent, så att läget stämmer i alla fönsterstorlekar.
    const map = event.currentTarget.getBoundingClientRect()
    const toPercent = (pixels, size) =>
      Math.min(100, Math.max(0, Math.round((pixels / size) * 1000) / 10))
    onMoveToken(selected.id, {
      x: toPercent(event.clientX - map.left, map.width),
      y: toPercent(event.clientY - map.top, map.height),
    })
    setSelectedId(null)
  }

  return (
    <div className="panel">
      <div
        onClick={handleMapClick}
        className={`relative overflow-hidden ${selected ? 'cursor-crosshair' : ''}`}
      >
        <IslandSvg />
        <div className="radar pointer-events-none absolute inset-0" />
        {tokens.map((token) => (
          <Token
            key={token.id}
            token={token}
            actor={actors.find((actor) => actor.id === token.actor_id)}
            selected={token.id === selectedId}
            clickThrough={Boolean(selected) && token.id !== selectedId}
            onSelect={
              onMoveToken && (() => setSelectedId(token.id === selectedId ? null : token.id))
            }
          />
        ))}
      </div>
      {onMoveToken && (
        <p className={`border-t border-line px-4 py-2 ${selected ? 'text-accent' : 'text-muted'}`}>
          {selected
            ? `Klicka på kartan där ${selected.label} ska stå. Klicka på markören igen för att avbryta.`
            : 'Klicka på en markör för att flytta den.'}
        </p>
      )}
    </div>
  )
}

export default Map
