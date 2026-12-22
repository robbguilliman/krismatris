import { useEffect, useRef, useState } from 'react'
import Button from './Button.jsx'
import MapAnnotations from './MapAnnotations.jsx' // agy: taktiska ritningar på kartan
import MapBackdrop from './MapBackdrop.jsx' // agy: stöd för egen kartbild + inbyggda kartor
import MapDrawBar from './MapDrawBar.jsx'
import { DRAW_COLORS, MAX_ANNOTATIONS } from './mapDrawTools.js'
import RadarRing from './RadarRing.jsx'
import Token from './Token.jsx'
import ZoneList from './ZoneList.jsx'
import { useFeature } from '../features.js'
import { nearbyTokens } from './nearby.js'
import { zoneAt } from './zoneAt.js'

// Vad som står under kartan, beroende på om markörerna får flyttas.
const MOVE_ADVICE = {
  setup: 'ställ upp markörerna fritt tills den första handlingen är sparad.',
  locked: 'använd läget i era argument. Flytta markörer efter att en handling har avgjorts.',
  open: 'flytta de markörer som utfallet påverkade.',
}

const DRAG_THRESHOLD = 5 // pixlar. Kortare rörelser räknas som ett klick.

// Räknar om pixlar till procent, så att läget stämmer i alla fönsterstorlekar.
const toPercent = (pixels, size) =>
  Math.min(100, Math.max(0, Math.round((pixels / size) * 1000) / 10))

// Kartan visar läget. Flytta genom att dra en markör, eller klicka på den och sedan på kartan.
// moveRule är 'setup', 'locked' eller 'open'. När flytt är låst går det bara att använda radarn,
// om inte spelledaren väljer Flytta ändå.
// selection är den valda markören, { tokenId, actionId }, eller null. Den ägs av ScenarioView,
// så att även handlingskorten kan välja en markör.
// Utan onMoveToken går kartan bara att läsa. ownActorId ramar in spelarens egna markörer.
// mapTemplate är scenariots karta, till exempel "island". Zonernas ytor kommer från backend.
// zoneHelp förklarar zonerna: vid hovring och i en lista under kartan.
// compact är den lilla kartan i spelledarvyn: på en bred skärm döljs förklaringarna under den.
// onConfirmToken(id, confirmed) bekräftar eller döljer den markör som senast klickades på.
function Map({
  tokens,
  actors,
  zones,
  annotations = [],
  mapTemplate,
  mapImageId = null,
  mapOverlay = 'none',
  onImageRatio,
  zoneHelp = false,
  compact = false,
  moveRule,
  neutralOpen = false,
  selection = null,
  ownActorId,
  onSelect,
  onMoveToken,
  onConfirmToken,
  drawing = false,
  onDrawingChange,
  onCreateAnnotation,
  onDeleteAnnotation,
  onClearAnnotations,
  hideAnnotationToggle = false,
}) {
  const [radarId, setRadarId] = useState(null) // markören som radarn söker runt
  const [drag, setDrag] = useState(null) // { id, x, y } medan en markör dras
  const [mapRatio, setMapRatio] = useState(1.25) // 1000/800 för inbyggda kartor
  const [showAnnotations, setShowAnnotations] = useState(true)
  const [drawTool, setDrawTool] = useState('arrow')
  const [drawColor, setDrawColor] = useState(DRAW_COLORS[0].hex)
  const [drawLabel, setDrawLabel] = useState('')
  const [drawDraft, setDrawDraft] = useState(null)
  const [drawBusy, setDrawBusy] = useState(false)
  const mapRef = useRef(null)
  const showsRadar = useFeature('radar')
  const ownerSeesHidden = useFeature('hidden_tokens')
  const grab = useRef(null) // var draget började
  const drawGrab = useRef(null) // pågående ritning i ritläge
  const selectedId = selection?.tokenId ?? null
  const selected = tokens.find((token) => token.id === selectedId)
  const locked = moveRule === 'locked'
  const isTokenLocked = (token) => locked && !(neutralOpen && token.actor_id === null)
  const onlyBig = compact ? 'lg:hidden' : ''
  const canDraw = Boolean(onCreateAnnotation)
  const isDrawing = canDraw && drawing
  const activeRatio = mapImageId ? mapRatio : 1.25
  const annotationsVisible = isDrawing || showAnnotations

  // Escape avslutar ritläget så spelledaren inte råkar rita när hen vill flytta markörer.
  useEffect(() => {
    if (!isDrawing) return undefined
    const onKey = (event) => {
      if (event.key === 'Escape') onDrawingChange?.(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [isDrawing, onDrawingChange])

  function handleImageRatio(ratio) {
    setMapRatio(ratio)
    onImageRatio?.(ratio)
  }

  // Markören valdes på ett handlingskort: visa kartan om den ligger utanför skärmen.
  useEffect(() => {
    if (!selection?.actionId) return
    const map = mapRef.current.getBoundingClientRect()
    if (map.top < 0 || map.bottom > window.innerHeight) {
      mapRef.current.scrollIntoView({ block: 'center' })
    }
  }, [selection])

  // Markörerna så som de syns just nu, även mitt i ett drag.
  const shown = tokens.map((token) => (drag?.id === token.id ? { ...token, ...drag } : token))
  const radarToken = shown.find((token) => token.id === (drag?.id ?? selectedId ?? radarId))
  const near = radarToken && showsRadar ? nearbyTokens(radarToken, shown) : []
  const radarOwner = actors.find((actor) => actor.id === radarToken?.actor_id)
  const hiddenNote = radarOwner && ownerSeesHidden
    ? `syns bara för dig och ${radarOwner.name}.`
    : 'syns bara för dig.'
  const activeZone = drag ? zoneAt(zones, drag) : undefined

  function mapPercent(event) {
    const map = mapRef.current.getBoundingClientRect()
    return {
      x: toPercent(event.clientX - map.left, map.width),
      y: toPercent(event.clientY - map.top, map.height),
    }
  }

  async function saveAnnotation(draft) {
    if (!onCreateAnnotation) return
    setDrawBusy(true)
    try {
      await onCreateAnnotation(draft)
      setDrawLabel('')
    } finally {
      setDrawBusy(false)
    }
  }

  function handleDrawDown(event) {
    if (!isDrawing || event.button !== 0 || drawBusy) return
    if (drawTool === 'erase' || annotations.length >= MAX_ANNOTATIONS) return
    event.preventDefault()
    const start = mapPercent(event)
    if (drawTool === 'cross') {
      saveAnnotation({
        kind: 'cross',
        x1: start.x,
        y1: start.y,
        x2: start.x,
        y2: start.y,
        color: drawColor,
        label: drawLabel.trim(),
      })
      return
    }
    event.currentTarget.setPointerCapture(event.pointerId)
    const initial = {
      kind: drawTool,
      x1: start.x,
      y1: start.y,
      x2: start.x,
      y2: start.y,
      color: drawColor,
      label: drawLabel.trim(),
    }
    drawGrab.current = initial
    setDrawDraft(initial)
  }

  function handleDrawMove(event) {
    if (!drawGrab.current) return
    const point = mapPercent(event)
    const next = { ...drawGrab.current, x2: point.x, y2: point.y }
    drawGrab.current = next
    setDrawDraft(next)
  }

  async function handleDrawUp(event) {
    if (!drawGrab.current) return
    const point = mapPercent(event)
    const finished = { ...drawGrab.current, x2: point.x, y2: point.y }
    drawGrab.current = null
    setDrawDraft(null)
    if (Math.hypot(finished.x2 - finished.x1, finished.y2 - finished.y1) < 2.2) return
    await saveAnnotation(finished)
  }

  function handleDrawCancel() {
    drawGrab.current = null
    setDrawDraft(null)
  }

  async function handleUndoAnnotation() {
    const latest = annotations.at(-1)
    if (!latest || !onDeleteAnnotation) return
    setDrawBusy(true)
    try {
      await onDeleteAnnotation(latest.id)
    } finally {
      setDrawBusy(false)
    }
  }

  function handleMapClick(event) {
    if (isDrawing) return
    if (!selected) {
      setRadarId(null) // ett klick på tom karta stänger av radarn
      return
    }
    const point = mapPercent(event)
    onMoveToken(selected.id, point)
    setRadarId(selected.id)
    onSelect(null)
  }

  function handleGrab(event, token) {
    if (isDrawing || event.button !== 0 || isTokenLocked(token)) return // bara vänster knapp, och bara när flytt är tillåten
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
    onSelect(null)
    await onMoveToken(id, position)
    // Visa det sparade läget, om inte en ny markör redan har börjat dras.
    setDrag((current) => (current === dropped ? null : current))
  }

  function handleSelect(token) {
    const wasDragged = grab.current?.moved
    grab.current = null
    if (wasDragged) return // webbläsaren skickar ett klick även efter ett drag
    if (isTokenLocked(token) && selectedId === null) {
      setRadarId(token.id === radarId ? null : token.id)
      return
    }
    const nextId = token.id === selectedId ? null : token.id
    onSelect(nextId && { tokenId: nextId, actionId: null })
    setRadarId(nextId)
  }

  function handleCancel() {
    grab.current = null
    setDrag(null)
  }

  return (
    <div className="panel">
      {isDrawing && (
        <MapDrawBar
          tool={drawTool}
          onTool={setDrawTool}
          color={drawColor}
          onColor={setDrawColor}
          label={drawLabel}
          onLabel={setDrawLabel}
          count={annotations.length}
          busy={drawBusy}
          onUndo={handleUndoAnnotation}
          onClear={() => onClearAnnotations?.()}
          onClose={() => onDrawingChange?.(false)}
        />
      )}
      <div
        ref={mapRef}
        onClick={handleMapClick}
        onPointerDown={handleDrawDown}
        onPointerMove={handleDrawMove}
        onPointerUp={handleDrawUp}
        onPointerCancel={handleDrawCancel}
        className={`@container relative overflow-hidden ${
          isDrawing
            ? drawTool === 'erase'
              ? 'cursor-default select-none'
              : 'cursor-crosshair touch-none select-none'
            : selected
              ? 'cursor-crosshair'
              : ''
        }`}
      >
        <MapBackdrop
          mapTemplate={mapTemplate}
          mapImageId={mapImageId}
          mapOverlay={mapOverlay}
          zones={zones}
          zoneHelp={zoneHelp}
          activeZone={activeZone}
          onImageRatio={handleImageRatio}
        />
        {annotationsVisible && (
          <MapAnnotations
            annotations={annotations}
            draft={drawDraft}
            aspectRatio={activeRatio}
            erasable={isDrawing && drawTool === 'erase'}
            onDelete={onDeleteAnnotation}
          />
        )}
        {showsRadar && radarToken && !isDrawing && (
          <RadarRing x={radarToken.x} y={radarToken.y} gliding={!drag} />
        )}
        {showsRadar && !radarToken && !isDrawing && (
          <div className="radar pointer-events-none absolute inset-0" />
        )}
        {shown.map((token) => (
          <Token
            key={token.id}
            token={token}
            small={compact}
            actor={actors.find((actor) => actor.id === token.actor_id)}
            selected={!isDrawing && token.id === selectedId}
            near={!isDrawing && near.includes(token)}
            own={ownActorId !== undefined && token.actor_id === ownActorId}
            dragging={drag?.id === token.id}
            locked={isTokenLocked(token) || isDrawing}
            clickThrough={isDrawing || (Boolean(selected) && token.id !== selectedId)}
            onSelect={!isDrawing && onMoveToken ? () => handleSelect(token) : undefined}
            dragHandlers={
              !isDrawing && onMoveToken
                ? {
                    onPointerDown: (event) => handleGrab(event, token),
                    onPointerMove: handleDrag,
                    onPointerUp: handleDrop,
                    onPointerCancel: handleCancel,
                  }
                : undefined
            }
          />
        ))}
      </div>
      {annotations.length > 0 && !isDrawing && !hideAnnotationToggle && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-4 py-1.5 text-xs text-muted">
          <span className="font-mono">
            {showAnnotations
              ? `Ritningar på kartan: ${annotations.length}`
              : `Ritningar dolda (${annotations.length})`}
          </span>
          <button
            type="button"
            onClick={() => setShowAnnotations((visible) => !visible)}
            className="font-mono text-accent underline-offset-2 hover:underline"
          >
            {showAnnotations ? 'Dölj ritningar' : 'Visa ritningar'}
          </button>
        </div>
      )}
      {onMoveToken && (
        <div className={`border-t border-line px-4 py-2 ${onlyBig}`}>
          <p>
            <strong className="font-mono text-accent">Kartan:</strong>{' '}
            {MOVE_ADVICE[moveRule]}
          </p>
          {moveRule === 'locked' && neutralOpen && (
            <p className="text-sm text-muted">
              Neutrala markörer kan flyttas redan i lägessteget (till exempel vid händelsekort).
            </p>
          )}
          {moveRule === 'open' && (
            <p className="text-sm text-muted">
              Använd knappen Flytta markör på handlingen, så sparas flytten där. Spelledaren avgör
              hur långt.
            </p>
          )}
        </div>
      )}
      {onMoveToken && (selected || !locked) && (
        <p className={`border-t border-line px-4 py-2 ${selected ? 'text-accent' : `text-muted ${onlyBig}`}`}>
          {selected
            ? `Klicka på kartan där ${selected.label} ska stå. Klicka på markören igen för att avbryta.`
            : 'Dra en markör för att flytta den, eller klicka på den och sedan på kartan.'}
        </p>
      )}
      {onMoveToken && !showsRadar && !radarToken && (
        <p className={`px-4 pb-2 ${onlyBig} ${locked ? 'border-t border-line pt-2' : ''}`}>
          Klicka på en markör för att bekräfta den eller dölja den.
        </p>
      )}
      {onMoveToken && showsRadar && (
        <p className={`px-4 pb-2 ${radarToken ? '' : onlyBig} ${locked ? 'border-t border-line pt-2' : ''}`}>
          {!radarToken && 'Radarn visar vem som är nära. Klicka på en markör för att söka runt den, bekräfta den eller dölja den.'}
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
      {onConfirmToken && radarToken && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line px-4 py-2">
          <p>
            <strong className="font-mono">{radarToken.label}</strong>{' '}
            {radarToken.confirmed ? 'syns för alla.' : hiddenNote}
          </p>
          <Button
            secondary
            type="button"
            onClick={() => onConfirmToken(radarToken.id, !radarToken.confirmed)}
          >
            {radarToken.confirmed ? 'Dölj' : 'Bekräfta position'}
          </Button>
          {locked && !selected && (
            <Button
              secondary
              type="button"
              onClick={() => onSelect({ tokenId: radarToken.id, actionId: null })}
            >
              Flytta ändå
            </Button>
          )}
        </div>
      )}
      {zoneHelp && (
        <div className={onlyBig}>
          <ZoneList zones={zones} active={activeZone} />
        </div>
      )}
    </div>
  )
}

export default Map
