import MapSheet from './MapSheet.jsx'

// Kartmallen "border": två sidor, ett gränsområde mellan dem och en övergång.
const FRAME = 'M100 40H960V760H100Z'
const BORDER_LINE = 'M510 40C480 130 530 210 500 300C485 350 500 380 500 420V760'
const EAST = `${BORDER_LINE}H960V40Z`
const ZONE_BORDERS = 'M390 40V760M610 40V760M100 400H960'
const ROADS = 'M100 590H960M245 590C260 450 220 330 250 120M790 590C760 450 820 330 780 120'

// Träd i gränsområdet, och hus på båda sidor.
const TREES = [
  [420, 150], [445, 190], [415, 230], [450, 270], [425, 320], [460, 345],
  [550, 140], [580, 180], [545, 225], [575, 265], [550, 310], [585, 345],
]
const HOUSES = [
  [160, 200], [185, 215], [290, 190], [310, 220], [165, 530], [300, 530], [320, 640], [170, 650],
  [690, 190], [715, 215], [840, 180], [865, 205], [700, 530], [850, 530], [870, 650], [715, 640],
]

const buildings = (
  <>
    {HOUSES.map(([x, y]) => (
      <rect key={`${x}-${y}`} x={x} y={y} width="14" height="14" fill="#a8c0cf" />
    ))}
    {/* Gränsstationen och bommarna */}
    <path d="M462 528H538V560H462Z" fill="#12303f" stroke="#e8f2f7" strokeWidth="3" />
    <path d="M440 570V612M560 570V612" stroke="#e8f2f7" strokeWidth="5" />
  </>
)

function BorderSvg(props) {
  return (
    <MapSheet {...props} above={buildings}>
      <path d={FRAME} fill="url(#land)" />
      <path d={EAST} fill="#06121d" fillOpacity="0.4" />
      <path d={FRAME} fill="none" stroke="#62e0e6" strokeWidth="3" />

      <path d={ROADS} fill="none" stroke="#a8c0cf" strokeOpacity="0.45" strokeWidth="5" />
      {TREES.map(([x, y]) => (
        <path
          key={`${x}-${y}`}
          d={`M${x} ${y}l-10 22h20z`}
          fill="#62e0e6"
          fillOpacity="0.3"
        />
      ))}
      <path
        d={ZONE_BORDERS}
        fill="none"
        stroke="#62e0e6"
        strokeOpacity="0.6"
        strokeWidth="2"
        strokeDasharray="10 8"
      />
      {/* Gränsen: en heldragen linje med tvärstreck */}
      <path d={BORDER_LINE} fill="none" stroke="#e8f2f7" strokeWidth="4" />
      <path
        d={BORDER_LINE}
        fill="none"
        stroke="#e8f2f7"
        strokeWidth="16"
        strokeDasharray="3 25"
      />
    </MapSheet>
  )
}

export default BorderSvg
