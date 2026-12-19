import MapSheet from './MapSheet.jsx'
import { zoneArea } from './zoneAt.js'

const GAP = 6 // luft mellan rutorna

// Kartmallen "grid": en ruta per zon, för scenarier där zonerna inte är riktiga platser.
function GridSvg(props) {
  return (
    <MapSheet {...props}>
      {props.zones.map((zone) => {
        const { x, y, width, height } = zoneArea(zone)
        return (
          <g key={zone.slot}>
            <rect
              x={x + GAP}
              y={y + GAP}
              width={width - 2 * GAP}
              height={height - 2 * GAP}
              fill="url(#land)"
              stroke="#62e0e6"
              strokeWidth="2"
            />
            <path
              d={`M${x + 30} ${y + 64}H${x + width - 30}`}
              stroke="#62e0e6"
              strokeOpacity="0.4"
              strokeWidth="2"
            />
          </g>
        )
      })}
    </MapSheet>
  )
}

export default GridSvg
