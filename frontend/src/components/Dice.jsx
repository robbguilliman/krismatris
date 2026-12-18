// Vilka av de nio rutorna på en tärningssida som har en prick.
const PIPS = {
  1: [4],
  2: [0, 8],
  3: [0, 4, 8],
  4: [0, 2, 6, 8],
  5: [0, 2, 4, 6, 8],
  6: [0, 2, 3, 5, 6, 8],
}

// Sidornas plats på kuben, och hur kuben vrids för att visa varje sida framåt.
const PLACE = {
  1: 'rotateY(0deg)',
  2: 'rotateX(90deg)',
  3: 'rotateY(90deg)',
  4: 'rotateY(-90deg)',
  5: 'rotateX(-90deg)',
  6: 'rotateY(180deg)',
}
const SHOW = {
  1: 'rotateY(0deg)',
  2: 'rotateX(-90deg)',
  3: 'rotateY(-90deg)',
  4: 'rotateY(90deg)',
  5: 'rotateX(90deg)',
  6: 'rotateY(-180deg)',
}

// Databasen sparar bara summan av slaget. Här väljs två tärningar som ger den summan.
// seed gör att samma handling alltid visar samma två tärningar.
function splitRoll(roll, seed) {
  const lowest = Math.max(1, roll - 6)
  const highest = Math.min(6, roll - 1)
  const first = lowest + (seed % (highest - lowest + 1))
  return [first, roll - first]
}

function Die({ value, delay }) {
  return (
    <div className="die">
      <div className="die-cube" style={{ '--show': SHOW[value], animationDelay: delay }}>
        {Object.entries(PIPS).map(([face, pips]) => (
          <div
            key={face}
            data-face={face}
            className="absolute inset-0 grid grid-cols-3 grid-rows-3 place-items-center rounded-lg border border-muted bg-ink p-1.5"
            style={{ transform: `${PLACE[face]} translateZ(1.5rem)` }}
          >
            {Array.from({ length: 9 }, (_, index) => (
              <span
                key={index}
                className={`size-2 rounded-full ${pips.includes(index) ? 'bg-night' : ''}`}
              />
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}

// Två tärningar som rullar in och stannar på rätt summa.
function Dice({ roll, seed }) {
  const [first, second] = splitRoll(roll, seed)

  return (
    <div className="flex gap-5 py-2 pl-1" role="img" aria-label={`Tärningar: ${first} och ${second}`}>
      <Die value={first} delay="0ms" />
      <Die value={second} delay="100ms" />
    </div>
  )
}

export default Dice
