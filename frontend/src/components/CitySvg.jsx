import MapSheet from './MapSheet.jsx'

// Kartmallen "city": stadsdelar runt ett centrum, en flod och en bro till den östra sidan.
const CITY =
  'M130 40 H930 C960 40 970 60 970 90 V710 C970 745 955 760 920 760 H140 C110 760 100 745 100 715 V80 C100 55 110 40 130 40 Z'
const RIVER = 'M690 -20 C650 90 715 190 685 300 C665 380 665 420 680 500 C705 610 645 700 690 820'
const ZONE_BORDERS = 'M100 280H580M100 520H580M320 280V520M580 40V760M770 40V760'
const STREETS =
  'M100 400H930M450 60V740M210 60V740M100 160H580M100 640H580M870 60V740M770 200H970M770 600H970'

// Kvarteren: [x, y, kolumner, rader] för varje grupp av hus.
const BLOCKS = [
  [125, 180, 3, 3], [235, 180, 7, 3], [475, 180, 3, 3], // norr
  [125, 310, 3, 2], [235, 310, 2, 2], [125, 430, 3, 2], [235, 430, 2, 2], // väster
  [125, 665, 3, 2], [235, 665, 7, 2], [475, 665, 3, 2], [235, 550, 7, 2], // söder
  [790, 225, 2, 4], [890, 225, 2, 4], [790, 430, 2, 5], [890, 430, 2, 5], // öster
]
const HOUSES = BLOCKS.flatMap(([x, y, columns, rows]) =>
  Array.from({ length: columns * rows }, (_, index) => [
    x + (index % columns) * 28,
    y + Math.floor(index / columns) * 28,
  ]),
)

const bridge = (
  <>
    <path d="M600 400H755" stroke="#06121d" strokeWidth="22" />
    <path d="M600 391H755M600 409H755" stroke="#e8f2f7" strokeWidth="3" />
    <path d="M630 385V415M678 385V415M726 385V415" stroke="#e8f2f7" strokeWidth="3" />
  </>
)

function CitySvg(props) {
  return (
    <MapSheet {...props} above={bridge}>
      <clipPath id="city">
        <path d={CITY} />
      </clipPath>
      <path d={CITY} fill="url(#land)" stroke="#62e0e6" strokeWidth="3" />

      <g clipPath="url(#city)" fill="none">
        <path d={STREETS} stroke="#a8c0cf" strokeOpacity="0.35" strokeWidth="4" />
        {/* Ringvägen runt centrum */}
        <circle cx="450" cy="400" r="88" stroke="#a8c0cf" strokeOpacity="0.55" strokeWidth="5" />
        <circle cx="450" cy="400" r="30" stroke="#62e0e6" strokeOpacity="0.5" strokeWidth="2" />
        {HOUSES.map(([x, y]) => (
          <rect
            key={`${x}-${y}`}
            x={x}
            y={y}
            width="18"
            height="18"
            fill="#a8c0cf"
            fillOpacity="0.22"
          />
        ))}
      </g>

      <g fill="none">
        <path d={RIVER} stroke="#62e0e6" strokeWidth="88" />
        <path d={RIVER} stroke="#06121d" strokeWidth="82" />
        <path d={RIVER} stroke="#62e0e6" strokeOpacity="0.12" strokeWidth="30" />
        <path
          d={ZONE_BORDERS}
          stroke="#62e0e6"
          strokeOpacity="0.6"
          strokeWidth="2"
          strokeDasharray="10 8"
        />
      </g>
    </MapSheet>
  )
}

export default CitySvg
