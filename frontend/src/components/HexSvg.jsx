import MapSheet from './MapSheet.jsx'
import { zoneArea } from './zoneAt.js'

// Hexagonens hörn. Ytan är den ruta som precis rymmer hexagonen, med platta sidor uppe och nere.
function corners({ x, y, width, height }) {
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

// Kartmallen "hex": tomma hexagoner med koordinater, A1 uppe till vänster. Bokstaven är
// kolumnen. Ytorna kommer från backend, precis som de andra kartornas zoner.
function HexSvg({ hideNames, ...props }) {
  const coordinates = !hideNames && (
    <g fill="#a8c0cf" fontSize="20" textAnchor="middle" className="font-mono">
      {props.zones.map((zone) => {
        const { x, y, width } = zoneArea(zone)
        return (
          <text key={zone.slot} x={x + width / 2} y={y + 23}>
            {zone.name}
          </text>
        )
      })}
    </g>
  )

  return (
    <MapSheet {...props} hideNames corners={corners} above={coordinates}>
      {props.zones.map((zone) => (
        <polygon
          key={zone.slot}
          points={corners(zoneArea(zone))}
          fill="url(#land)"
          fillOpacity="0.55"
          stroke="#62e0e6"
          strokeOpacity="0.5"
          strokeWidth="2"
        />
      ))}
    </MapSheet>
  )
}

export default HexSvg
