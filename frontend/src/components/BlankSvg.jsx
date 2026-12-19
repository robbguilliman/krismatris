import MapSheet from './MapSheet.jsx'
import { zoneArea } from './zoneAt.js'

// Kartmallen "blank": ett tomt rutnät med koordinater, A1 uppe till vänster.
// Rutorna kommer från backend, precis som de andra kartornas zoner.
function BlankSvg({ hideNames, ...props }) {
  const coordinates = !hideNames && (
    <g fill="#a8c0cf" fontSize="20" className="font-mono">
      {props.zones.map((zone) => {
        const { x, y } = zoneArea(zone)
        return (
          <text key={zone.slot} x={x + 8} y={y + 24}>
            {zone.name}
          </text>
        )
      })}
    </g>
  )

  return (
    <MapSheet {...props} hideNames above={coordinates}>
      {props.zones.map((zone) => (
        <rect
          key={zone.slot}
          {...zoneArea(zone)}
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

export default BlankSvg
