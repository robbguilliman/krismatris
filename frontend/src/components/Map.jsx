import { useRef, useState } from 'react'
import IslandSvg from './IslandSvg.jsx'
import RadarRing from './RadarRing.jsx'
import Token from './Token.jsx'
import ZoneList from './ZoneList.jsx'
import { nearbyTokens } from './nearby.js'
import { playDrop } from './sounds.js'
import { zoneAt } from './zoneAt.js'

const DRAG_THRESHOLD = 5 // pixlar. Kortare rörelser räknas som ett klick.

// Räknar om pixlar till procent, så att läget stämmer i alla fönsterstorlekar.
const toPercent = (pixels, size) =>
  Math.min(100, Math.max(0, Math.round((pixels / size) * 1000) / 10))

// Kartan visar läget. Flytta genom att dra en markör, eller klicka på den och sedan på kartan.
// turnOpen är true tills draget har börjat avgöras. Det styr bara rådet under kartan.
// Utan onMoveToken går kartan bara att läsa (i efterhandsanalysen).
function Map({ tokens, actors, zones = [], turnOpen, onMoveToken }) {
  const [selectedId, setSelectedId] = useState(null)
  const [radarId, setRadarId] = useState(null) // markören som radarn söker runt
  const [drag, setDrag] = useState(null) // { id, x, y } medan en markör dras
  const mapRef = useRef(null)
  const grab = useRef(null) // var draget började
  const selected = tokens.find((token) => token.id === selectedId)

  // Markörerna så som de syns just nu, även mitt i ett drag.
  const shown = tokens.map((token) => (drag?.id === token.id ? { ...token, ...drag } : token))
  const radarToken = shown.find((token) => token.id === radarId)
  const near = radarToken ? nearbyTokens(radarToken, shown) : []
  const activeZone = drag ? zoneAt(zones, drag) : undefined

  async function moveToken(id, position) {
    if (await onMoveToken(id, position)) playDrop()
  }

  function handleMapClick(event) {
    if (!selected) {
      setRadarId(null) // ett klick på tom karta stänger av radarn
      return
    }
    const map = mapRef.current.getBoundingClientRect()
    moveToken(selected.id, {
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
    if (!position) return
    setDrag({ id: grab.current.token.id, ...position })
    setRadarId(grab.current.token.id)
  }

  async function handleDrop(event) {
    const position = dragPosition(event)
    if (!position) return // ett vanligt klick, som handleSelect tar hand om
    const { id } = grab.current.token
    const dropped = { id, ...position }
    setDrag(dropped)
    setSelectedId(null)
    await moveToken(id, position)
    // Visa det sparade läget, om inte en ny markör redan har börjat dras.
    setDrag((current) => (current === dropped ? null : current))
  }

  function handleSelect(token) {
    const wasDragged = grab.current?.moved
    grab.current = null
    if (wasDragged) return // webbläsaren skickar ett klick även efter ett drag
    const nextId = token.id === selectedId ? null : token.id
    setSelectedId(nextId)
    setRadarId(nextId)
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
        {radarToken ? (
          <RadarRing x={radarToken.x} y={radarToken.y} gliding={!drag} />
        ) : (
          <div className="radar pointer-events-none absolute inset-0" />
        )}
        {shown.map((token) => (
          <Token
            key={token.id}
            token={token}
            actor={actors.find((actor) => actor.id === token.actor_id)}
            selected={token.id === selectedId}
            near={near.includes(token)}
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
        <div className="border-t border-line px-4 py-2">
          <p>
            <strong className="font-mono text-accent">Nu:</strong>{' '}
            {turnOpen
              ? 'använd läget i era argument. Flytta när handlingarna är avgjorda.'
              : 'flytta de markörer som utfallet påverkade.'}
          </p>
          <p className="text-sm text-muted">
            Ingen gräns för hur långt, men flytten ska följa av en handling eller händelse.
            Spelledaren avgör.
          </p>
        </div>
      )}
      {onMoveToken && (
        <p className={`border-t border-line px-4 py-2 ${selected ? 'text-accent' : 'text-muted'}`}>
          {selected
            ? `Klicka på kartan där ${selected.label} ska stå. Klicka på markören igen för att avbryta.`
            : 'Dra en markör för att flytta den, eller klicka på den och sedan på kartan.'}
        </p>
      )}
      {onMoveToken && (
        <p className="px-4 pb-2">
          {!radarToken && 'Radarn visar vem som är nära. Klicka på en markör för att söka runt den.'}
          {radarToken && (
            <>
              <strong className="font-mono text-accent">Nära {radarToken.label}:</strong>{' '}
              {near.map((token) => token.label).join(', ') || 'ingen annan markör'}
              <span className="block text-sm text-muted">
                Markörer i ringen är nära. Använd det som argument eller motargument.
              </span>
            </>
          )}
        </p>
      )}
      {zones.length > 0 && <ZoneList zones={zones} active={activeZone} />}
    </div>
  )
}

export default Map
