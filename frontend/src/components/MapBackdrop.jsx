import { MAP_DRAWINGS } from './mapDrawings.js'
import { zoneArea } from './zoneAt.js'

function hexCorners({ x, y, width, height }) {
  const middle = y + height / 2
  return [
    [x + width / 4, y],
    [x + (width * 3) / 4, y],
    [x + width, middle],
    [x + (width * 3) / 4, y + height],
    [x + width / 4, y + height],
    [x, middle],
  ]
    .map((point) => point.join(','))
    .join(' ')
}

// agy: Ritar antingen en av de 7 inbyggda SVG-kartorna eller en uppladdad egen kartbild
// (med valfritt rutnät eller hexagonnät A1–H6 ovanpå). Bilden visas i sina riktiga proportioner.
function MapBackdrop({
  mapTemplate,
  mapImageId = null,
  mapOverlay = 'none',
  zones = [],
  zoneHelp = false,
  activeZone,
  hideNames = false,
  onImageRatio,
}) {
  if (!mapImageId) {
    const Drawing = MAP_DRAWINGS[mapTemplate]
    if (!Drawing) return null
    return (
      <Drawing
        zones={zones}
        zoneHelp={zoneHelp}
        activeZone={activeZone}
        hideNames={hideNames}
      />
    )
  }

  const showGrid = (mapOverlay === 'blank' || mapOverlay === 'hex') && zones.length > 0
  const isHex = mapOverlay === 'hex'

  return (
    <div className="relative bg-night">
      <img
        src={`/api/map-images/${mapImageId}`}
        alt="Egen karta"
        draggable={false}
        onLoad={
          onImageRatio
            ? (event) => {
                const { naturalWidth, naturalHeight } = event.currentTarget
                if (naturalWidth && naturalHeight) onImageRatio(naturalWidth / naturalHeight)
              }
            : undefined
        }
        className="block w-full select-none"
      />
      {showGrid && (
        <svg
          viewBox="0 0 1000 800"
          preserveAspectRatio="none"
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full"
        >
          {zones.map((zone) => {
            const area = zoneArea(zone)
            const isActive = activeZone?.slot === zone.slot
            const fill = isActive ? '#62e0e6' : 'transparent'
            const fillOpacity = isActive ? 0.32 : 0
            return isHex ? (
              <polygon
                key={zone.slot}
                points={hexCorners(area)}
                fill={fill}
                fillOpacity={fillOpacity}
                stroke="#62e0e6"
                strokeOpacity="0.65"
                strokeWidth="2"
              />
            ) : (
              <rect
                key={zone.slot}
                {...area}
                fill={fill}
                fillOpacity={fillOpacity}
                stroke="#62e0e6"
                strokeOpacity="0.65"
                strokeWidth="2"
              />
            )
          })}
          {!hideNames && (
            <g
              fill="#e8f2f7"
              stroke="#06121d"
              strokeWidth="5"
              paintOrder="stroke"
              fontSize="20"
              textAnchor={isHex ? 'middle' : 'start'}
              className="font-mono font-bold"
            >
              {zones.map((zone) => {
                const { x, y, width } = zoneArea(zone)
                return (
                  <text
                    key={zone.slot}
                    x={isHex ? x + width / 2 : x + 8}
                    y={isHex ? y + 24 : y + 24}
                  >
                    {zone.name}
                  </text>
                )
              })}
            </g>
          )}
        </svg>
      )}
    </div>
  )
}

export default MapBackdrop
