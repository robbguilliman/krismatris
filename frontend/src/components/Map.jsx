import { useRef, useState } from 'react'
import IslandSvg from './IslandSvg.jsx'
import Token from './Token.jsx'
import ZoneList from './ZoneList.jsx'
import { zoneAt } from './zoneAt.js'

const DRAG_THRESHOLD = 5 // pixlar. Kortare rörelser räknas som ett klick.

// Räknar om pixlar till procent, så att läget stämmer i alla fönsterstorlekar.
const toPercent = (pixels, size) =>
  Math.min(100, Math.max(0, Math.round((pixels / size) * 1000) / 10))

// Kartan visar läget. Flytta genom att dra en markör, eller klicka på den och sedan på kartan.
// Utan onMoveToken går kartan bara att läsa (i efterhandsanalysen).
function Map({ tokens, actors, zones = [], onMoveToken }) {
  const [selectedId, setSelectedId] = useState(null)
  const [drag, setDrag] = useState(null) // { id, x, y } medan en markör dras
  const mapRef = useRef(null)
  const grab = useRef(null) // var draget började
  const selected = tokens.find((token) => token.id === selectedId)

  const activeZone = drag ? zoneAt(zones, drag) : undefined

  function handleMapClick(event) {
    if (!selected) return
    const map = mapRef.current.getBoundingClientRect()
    onMoveToken(selected.id, {
      x: toPercent(event.clientX - map.left, map.width),
      y: toPercent(event.clientY - map.top, map.height),
    })
    setSelectedId(null)
  }

  function handleGrab(event, token) {
    if (event.button !== 0) return // bara vänster knapp
    event.currentTarget.setPointerCapture(event.pointerId) // följ pekaren även utanför markören
    grab.current = { token, startX: event.clientX, startY: event.clientY, moved: false }
  }

  // Ger markörens nya läge, eller null om pekaren knappt har rört sig.
  function dragPosition(event) {
    if (!grab.current) return null
    const { token, startX, startY } = grab.current
    const dx = event.clientX - startX
    const dy = event.clientY - startY
    if (!grab.current.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD) return null
    grab.current.moved = true
    const map = mapRef.current.getBoundingClientRect()
    return {
      x: toPercent((token.x / 100) * map.width + dx, map.width),
      y: toPercent((token.y / 100) * map.height + dy, map.height),
    }
  }

  function handleDrag(event) {
    const position = dragPosition(event)
    if (position) setDrag({ id: grab.current.token.id, ...position })
  }

  async function handleDrop(event) {
    const position = dragPosition(event)
    if (!position) return // ett vanligt klick, som handleSelect tar hand om
    const { id } = grab.current.token
    const dropped = { id, ...position }
    setDrag(dropped)
    setSelectedId(null)
    await onMoveToken(id, position)
    // Visa det sparade läget, om inte en ny markör redan har börjat dras.
    setDrag((current) => (current === dropped ? null : current))
  }

  function handleSelect(token) {
    const wasDragged = grab.current?.moved
    grab.current = null
    if (wasDragged) return // webbläsaren skickar ett klick även efter ett drag
    setSelectedId(token.id === selectedId ? null : token.id)
  }

  function handleCancel() {
    grab.current = null
    setDrag(null)
  }

  return (
    <div className="panel">
      <div
        ref={mapRef}
        onClick={handleMapClick}
        className={`relative overflow-hidden ${selected ? 'cursor-crosshair' : ''}`}
      >
        <IslandSvg activeZone={activeZone} />
        <div className="radar pointer-events-none absolute inset-0" />
        {tokens.map((token) => (
          <Token
            key={token.id}
            token={drag?.id === token.id ? { ...token, ...drag } : token}
            actor={actors.find((actor) => actor.id === token.actor_id)}
            selected={token.id === selectedId}
            dragging={drag?.id === token.id}
            clickThrough={Boolean(selected) && token.id !== selectedId}
            onSelect={onMoveToken && (() => handleSelect(token))}
            dragHandlers={
              onMoveToken && {
                onPointerDown: (event) => handleGrab(event, token),
                onPointerMove: handleDrag,
                onPointerUp: handleDrop,
                onPointerCancel: handleCancel,
              }
            }
          />
        ))}
      </div>
      {onMoveToken && (
        <p className={`border-t border-line px-4 py-2 ${selected ? 'text-accent' : 'text-muted'}`}>
          {selected
            ? `Klicka på kartan där ${selected.label} ska stå. Klicka på markören igen för att avbryta.`
            : 'Dra en markör för att flytta den, eller klicka på den och sedan på kartan.'}
        </p>
      )}
      {zones.length > 0 && <ZoneList zones={zones} active={activeZone} />}
    </div>
  )
}

export default Map
