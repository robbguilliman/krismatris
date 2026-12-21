import MapBackdrop from './MapBackdrop.jsx'
import Token from './Token.jsx'
import { zoneAt } from './zoneAt.js'

// agy: kläm till 0..100 precis som i Map.jsx så klick på ramen inte ger 422
const toPercent = (pixels, size) =>
  Math.min(100, Math.max(0, Math.round((pixels / size) * 1000) / 10))

// En karta att klicka på för att välja en plats. token är den nya markören, med x och y null
// tills platsen är vald. De andra markörerna visas, så att man ser vad som står var.
function PlacePicker({
  mapTemplate,
  mapImageId = null,
  mapOverlay = 'none',
  zones,
  tokens,
  actors,
  token,
  onPick,
}) {
  const placed = token.x !== null
  const zone = placed ? zoneAt(zones, token) : undefined
  const ownerOf = (item) => actors.find((actor) => actor.id === item.actor_id)

  function handleClick(event) {
    const map = event.currentTarget.getBoundingClientRect()
    onPick({
      x: toPercent(event.clientX - map.left, map.width),
      y: toPercent(event.clientY - map.top, map.height),
    })
  }

  return (
    <div>
      <p className={placed ? '' : 'text-accent'} aria-live="polite">
        {placed
          ? `Placeras: ${zone ? zone.name : 'utanför zonerna'}. Klicka igen för att ändra.`
          : 'Klicka på kartan där markören ska stå.'}
      </p>
      <div
        data-testid="place-picker"
        onClick={handleClick}
        className="@container relative mt-2 max-w-2xl cursor-crosshair overflow-hidden border border-line"
      >
        <MapBackdrop
          mapTemplate={mapTemplate}
          mapImageId={mapImageId}
          mapOverlay={mapOverlay}
          zones={zones}
          activeZone={zone}
        />
        {tokens.map((item) => (
          <div key={item.id} className="pointer-events-none opacity-60">
            <Token token={item} actor={ownerOf(item)} />
          </div>
        ))}
        {placed && (
          <div className="pointer-events-none">
            <Token token={token} actor={ownerOf(token)} selected />
          </div>
        )}
      </div>
    </div>
  )
}

export default PlacePicker
