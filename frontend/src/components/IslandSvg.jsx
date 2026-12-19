import { zoneHint } from './zoneAt.js'

// Kartmallen "island": en stiliserad ö. Rutan är 1000 x 800, så 10 enheter i x är 1 % av bredden.
const ISLAND =
  'M330 150 C420 70 560 60 650 110 C740 160 730 240 790 300 C840 350 830 440 780 490 ' +
  'C730 540 720 610 650 680 C580 745 450 750 390 690 C340 640 310 590 230 560 ' +
  'C130 525 90 450 130 370 C160 310 250 300 270 240 C280 205 295 180 330 150 Z'
const MAINLAND = 'M1000 230 C950 290 930 350 952 400 C970 450 930 530 1000 590 Z'

const ZONE_BORDERS =
  'M200 290 C400 260 600 300 850 270 M360 270 C380 380 350 480 380 600 M330 575 C480 545 650 570 780 545'

// Där zonens namn skrivs, per plats på kartmallen. Platserna är desamma som MAP_TEMPLATES i
// backend/zones.py. width är utrymmet, och ett långt namn skrivs mindre för att få plats.
const LABELS = {
  north: { x: 500, y: 140, width: 420 },
  west: { x: 245, y: 385, width: 290 },
  center: { x: 590, y: 345, width: 380 },
  south: { x: 530, y: 605, width: 420 },
  bridge: { x: 882, y: 365, width: 226 },
}
const FONT_SIZE = 27
const labelSize = (zone) =>
  Math.min(FONT_SIZE, LABELS[zone.slot].width / (zone.name.length * 0.65)) // ett tecken är 0,6 brett

const BUILDINGS = [
  [640, 385], [668, 392], [652, 415], [690, 425], [625, 440], [712, 395], // Centralorten
  [455, 195], [610, 175], [655, 225], // Norra byarna
  [610, 655], [585, 675], // Hamnen
]

// Zonens yta i kartans enheter. Allt utom bron klipps av öns kust.
const zoneArea = (zone) => ({
  x: zone.left * 10,
  y: zone.top * 8,
  width: (zone.right - zone.left) * 10,
  height: (zone.bottom - zone.top) * 8,
  clipPath: zone.slot === 'bridge' ? undefined : 'url(#island)',
})

// zones är scenariots zoner. Med zoneHelp visas en förklaring när man hovrar över dem.
// activeZone är zonen som en markör just nu dras över. Den lyses upp.
function IslandSvg({ zones, zoneHelp, activeZone }) {
  return (
    <svg viewBox="0 0 1000 800" className="block w-full" role="img" aria-label="Karta">
      <defs>
        <clipPath id="island">
          <path d={ISLAND} />
        </clipPath>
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

      {/* Djupkurvor runt ön */}
      <g fill="none" stroke="#62e0e6" strokeLinejoin="round">
        <path d={ISLAND} strokeOpacity="0.06" strokeWidth="90" />
        <path d={ISLAND} strokeOpacity="0.1" strokeWidth="40" />
      </g>

      <path d={MAINLAND} fill="url(#land)" stroke="#62e0e6" strokeWidth="2" />
      <path d="M800 400H960" stroke="#06121d" strokeWidth="18" />
      <path d="M800 392H956M800 408H956" stroke="#e8f2f7" strokeWidth="3" />
      <path d="M840 386V414M880 386V414M920 386V414" stroke="#e8f2f7" strokeWidth="3" />

      <path d={ISLAND} fill="url(#land)" stroke="#62e0e6" strokeWidth="3" />
      <g clipPath="url(#island)" fill="none">
        {/* Höjdkurvor */}
        <g stroke="#62e0e6" strokeOpacity="0.14" strokeWidth="2">
          <path d={ISLAND} transform="translate(95 82) scale(0.8)" />
          <path d={ISLAND} transform="translate(190 164) scale(0.6)" />
        </g>
        <path d={ZONE_BORDERS} stroke="#62e0e6" strokeOpacity="0.6" strokeWidth="2" strokeDasharray="10 8" />
        {/* Vägar */}
        <path
          d="M800 400H560C440 400 360 480 200 480M600 400C560 300 520 260 540 170M620 400C640 520 590 600 580 700"
          stroke="#a8c0cf"
          strokeOpacity="0.45"
          strokeWidth="4"
        />
      </g>

      {activeZone && <rect {...zoneArea(activeZone)} fill="#62e0e6" fillOpacity="0.35" />}

      {/* Transformatorstation, byggnader och färjeläge */}
      <path d="M222 305h-18l-12 26h14l-8 24 28-32h-14z" fill="#e8f2f7" />
      {BUILDINGS.map(([x, y]) => (
        <rect key={`${x}-${y}`} x={x} y={y} width="14" height="14" fill="#a8c0cf" />
      ))}
      <path d="M560 728V772M540 772H580" stroke="#e8f2f7" strokeWidth="5" />

      <g
        fill="#e8f2f7"
        stroke="#06121d"
        strokeWidth="6"
        paintOrder="stroke"
        textAnchor="middle"
        className="font-mono font-bold"
      >
        {zones.map((zone) => (
          <text
            key={zone.slot}
            x={LABELS[zone.slot].x}
            y={LABELS[zone.slot].y}
            fontSize={labelSize(zone)}
          >
            {zone.name}
          </text>
        ))}
      </g>

      {/* Osynliga ytor överst, så att hela zonen reagerar på hovring */}
      {zoneHelp &&
        zones.map((zone) => (
          <rect key={zone.slot} {...zoneArea(zone)} fill="transparent">
            <title>{`${zone.name}: ${zoneHint(zone)}`}</title>
          </rect>
        ))}
    </svg>
  )
}

export default IslandSvg
