import MapSheet from './MapSheet.jsx'

// Kartmallen "coast": hav till vänster, en hamnvik i mitten och inland till höger.
const SHORE =
  'M350 -20 C320 60 385 130 355 200 C335 245 350 280 365 300 C390 325 430 320 440 350 ' +
  'C452 385 452 420 440 450 C430 480 385 480 362 505 C335 540 385 610 350 680 C332 720 365 770 345 820'
const LAND = `${SHORE} H1020 V-20 Z`
const ZONE_BORDERS = 'M620 40V760M350 288H620M350 512H620M100 40V760'
const ROADS = 'M450 400H620C720 400 760 330 960 330M530 400C520 280 500 180 520 60M530 400C560 520 500 640 520 750M720 372C740 500 800 600 780 740'
const BUILDINGS = [
  [470, 350], [495, 350], [470, 430], [495, 430], [525, 435], // hamnen
  [480, 170], [505, 185], [470, 630], [500, 645], [528, 625], // kustbyar
  [790, 290], [815, 300], [840, 285], [800, 345], [830, 350], [860, 310], [780, 620], // inlandet
]

const buildings = (
  <>
    {BUILDINGS.map(([x, y]) => (
      <rect key={`${x}-${y}`} x={x} y={y} width="14" height="14" fill="#a8c0cf" />
    ))}
    {/* Kajer och fyr */}
    <path d="M446 375H385M446 425H385" stroke="#e8f2f7" strokeWidth="5" />
    <path d="M372 246l8 -26h8l8 26z" fill="#e8f2f7" />
  </>
)

function CoastSvg(props) {
  return (
    <MapSheet {...props} above={buildings}>
      {/* Djupkurvor utanför stranden */}
      <g fill="none" stroke="#62e0e6" strokeLinejoin="round">
        <path d={SHORE} strokeOpacity="0.06" strokeWidth="150" />
        <path d={SHORE} strokeOpacity="0.1" strokeWidth="60" />
      </g>

      <path d={LAND} fill="url(#land)" stroke="#62e0e6" strokeWidth="3" />

      {/* Höjdkurvor i inlandet */}
      <g fill="none" stroke="#62e0e6" strokeOpacity="0.14" strokeWidth="2">
        <path d="M690 560C760 470 900 480 930 570C950 660 860 730 770 710C690 690 650 620 690 560Z" />
        <path d="M740 580C790 520 870 530 890 585C900 640 850 680 790 670C735 660 715 615 740 580Z" />
        <path d="M680 180C740 90 880 80 930 150C950 210 880 250 800 245C720 245 660 225 680 180Z" />
      </g>
      <path
        d={ZONE_BORDERS}
        fill="none"
        stroke="#62e0e6"
        strokeOpacity="0.6"
        strokeWidth="2"
        strokeDasharray="10 8"
      />
      <path d={ROADS} fill="none" stroke="#a8c0cf" strokeOpacity="0.45" strokeWidth="4" />
    </MapSheet>
  )
}

export default CoastSvg
