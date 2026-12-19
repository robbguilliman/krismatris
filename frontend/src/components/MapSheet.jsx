import { describeZone, zoneArea } from './zoneAt.js'

const FONT_SIZE = 27
const SMALL = 20 // ett namn som hade blivit mindre än så delas på två rader
const CHARACTER = 0.65 // ett tecken är 0,6 brett i förhållande till textens storlek

// Utan egen plats skrivs namnet överst i zonen.
function labelPlace(zone) {
  const { x, y, width } = zoneArea(zone)
  return { x: x + width / 2, y: y + 45, width: width - 20 }
}

const fontSize = (lines, width) =>
  Math.min(FONT_SIZE, width / (Math.max(...lines.map((line) => line.length)) * CHARACTER))

// Namnet på en rad, eller på två om det är för långt. Delas vid mellanslaget närmast mitten.
function splitName(name, width) {
  if (fontSize([name], width) >= SMALL || !name.includes(' ')) return [name]
  const words = name.split(' ')
  const options = words.slice(1).map((_, index) => [
    words.slice(0, index + 1).join(' '),
    words.slice(index + 1).join(' '),
  ])
  const longest = (lines) => Math.max(...lines.map((line) => line.length))
  return options.reduce((best, lines) => (longest(lines) < longest(best) ? lines : best))
}

function ZoneName({ name, x, y, width }) {
  const lines = splitName(name, width)
  return (
    <text x={x} y={y} fontSize={fontSize(lines, width)}>
      {lines.map((line, index) => (
        <tspan key={index} x={x} dy={index === 0 ? 0 : '1.1em'}>
          {line}
        </tspan>
      ))}
    </text>
  )
}

// Zonens yta: en rektangel, eller en annan form om kartan har gett den hörn.
function ZoneShape({ zone, corners, clipZone, ...look }) {
  if (corners) return <polygon points={corners(zoneArea(zone))} {...look} />
  return <rect {...zoneArea(zone)} clipPath={clipZone?.(zone)} {...look} />
}

// Det som alla kartor har gemensamt: bakgrund, zonernas namn, den upplysta zonen och hovring.
// children är själva ritningen. above ritas ovanpå den upplysta zonen.
// zones är scenariots zoner. Med zoneHelp visas en förklaring när man hovrar över dem.
// activeZone är zonen som en markör just nu dras över. Den lyses upp.
// hideNames används för små bilder, där namnen inte går att läsa.
// labels kan ge egna platser för namnen, och clipZone(zone) en form som klipper zonens yta.
// corners(yta) ger hörnen om zonerna inte är rektanglar.
function MapSheet({
  zones,
  zoneHelp,
  activeZone,
  hideNames = false,
  labels,
  clipZone,
  corners,
  above,
  children,
}) {
  const shape = { corners, clipZone }

  return (
    <svg viewBox="0 0 1000 800" className="block w-full" role="img" aria-label="Karta">
      <defs>
        <linearGradient id="land" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#24566a" />
          <stop offset="1" stopColor="#12303f" />
        </linearGradient>
      </defs>

      <rect width="1000" height="800" fill="#06121d" />
      <g stroke="#62e0e6" strokeOpacity="0.1">
        {Array.from({ length: 9 }, (_, i) => (
          <path key={i} d={`M${(i + 1) * 100} 0V800`} />
        ))}
        {Array.from({ length: 7 }, (_, i) => (
          <path key={i} d={`M0 ${(i + 1) * 100}H1000`} />
        ))}
      </g>

      {children}

      {activeZone && <ZoneShape zone={activeZone} {...shape} fill="#62e0e6" fillOpacity="0.35" />}

      {above}

      <g
        fill="#e8f2f7"
        stroke="#06121d"
        strokeWidth="6"
        paintOrder="stroke"
        textAnchor="middle"
        className="font-mono font-bold"
      >
        {!hideNames &&
          zones.map((zone) => (
            <ZoneName
              key={zone.slot}
              name={zone.name}
              {...(labels?.[zone.slot] ?? labelPlace(zone))}
            />
          ))}
      </g>

      {/* Osynliga ytor överst, så att hela zonen reagerar på hovring */}
      {zoneHelp &&
        zones.map((zone) => (
          <ZoneShape key={zone.slot} zone={zone} {...shape} fill="transparent">
            <title>{describeZone(zone, ': ')}</title>
          </ZoneShape>
        ))}
    </svg>
  )
}

export default MapSheet
