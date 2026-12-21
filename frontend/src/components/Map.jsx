import { useEffect, useRef, useState } from 'react'
import Button from './Button.jsx'
import MapBackdrop from './MapBackdrop.jsx' // agy: stöd för egen kartbild + inbyggda kartor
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
  mapTemplate,
  mapImageId = null,
  mapOverlay = 'none',
  onImageRatio,
  zoneHelp = false,
  compact = false,
  moveRule,
  selection = null,
  ownActorId,
  onSelect,
  onMoveToken,
  onConfirmToken,
}) {
  const [radarId, setRadarId] = useState(null) // markören som radarn söker runt
  const [drag, setDrag] = useState(null) // { id, x, y } medan en markör dras
  const mapRef = useRef(null)
  const showsRadar = useFeature('radar')
  const ownerSeesHidden = useFeature('hidden_tokens')
  const grab = useRef(null) // var draget började
  const selectedId = selection?.tokenId ?? null
  const selected = tokens.find((token) => token.id === selectedId)
  const locked = moveRule === 'locked'
  const onlyBig = compact ? 'lg:hidden' : ''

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

  function handleMapClick(event) {
    if (!selected) {
      setRadarId(null) // ett klick på tom karta stänger av radarn
      return
    }
    const map = mapRef.current.getBoundingClientRect()
    onMoveToken(selected.id, {
      x: toPercent(event.clientX - map.left, map.width),
      y: toPercent(event.clientY - map.top, map.height),
    })
    setRadarId(selected.id)
    onSelect(null)
  }

  function handleGrab(event, token) {
    if (event.button !== 0 || locked) return // bara vänster knapp, och bara när flytt är tillåten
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
    if (locked && selectedId === null) {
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
      <div
        ref={mapRef}
        onClick={handleMapClick}
        className={`@container relative overflow-hidden ${selected ? 'cursor-crosshair' : ''}`}
      >
        <MapBackdrop
          mapTemplate={mapTemplate}
          mapImageId={mapImageId}
          mapOverlay={mapOverlay}
          zones={zones}
          zoneHelp={zoneHelp}
          activeZone={activeZone}
          onImageRatio={onImageRatio}
        />
        {showsRadar && radarToken && (
          <RadarRing x={radarToken.x} y={radarToken.y} gliding={!drag} />
        )}
        {showsRadar && !radarToken && (
          <div className="radar pointer-events-none absolute inset-0" />
        )}
        {shown.map((token) => (
          <Token
            key={token.id}
            token={token}
            small={compact}
            actor={actors.find((actor) => actor.id === token.actor_id)}
            selected={token.id === selectedId}
            near={near.includes(token)}
            own={ownActorId !== undefined && token.actor_id === ownActorId}
            dragging={drag?.id === token.id}
            locked={locked}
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
        <div className={`border-t border-line px-4 py-2 ${onlyBig}`}>
          <p>
            <strong className="font-mono text-accent">Kartan:</strong>{' '}
            {MOVE_ADVICE[moveRule]}
          </p>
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
