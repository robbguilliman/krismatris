// Hur bra läget är enligt indikatorn. Ett högt värde är bra eller dåligt beroende på
// higher_is_better, så färgen visar läget och inte bara riktningen.
const LEVELS = [
  { from: 0.7, label: 'Bra', text: 'text-green-400', bar: 'bg-green-400' },
  { from: 0.4, label: 'Osäkert', text: 'text-amber-300', bar: 'bg-amber-300' },
  { from: 0, label: 'Dåligt', text: 'text-red-400', bar: 'bg-red-400' },
]

export function indicatorLevel({ value, min_value, max_value, higher_is_better }) {
  const share = (value - min_value) / (max_value - min_value)
  const goodness = higher_is_better ? share : 1 - share
  // Marginalen tar bort avrundningsfel, till exempel 1 - 0,6 = 0,4.
  return LEVELS.find((level) => goodness >= level.from - 0.001)
}

// Skalans nivåer från lägsta till högsta värdet: [{ level, from, to }]. Mätaren visar dem, så
// att det syns var gränserna går.
export function levelRanges(indicator) {
  const ranges = []
  for (let value = indicator.min_value; value <= indicator.max_value; value++) {
    const level = indicatorLevel({ ...indicator, value })
    if (ranges.at(-1)?.level === level) ranges.at(-1).to = value
    else ranges.push({ level, from: value, to: value })
  }
  return ranges
}

// En ändring som pil och siffra: ▲1 eller ▼2.
export const formatDelta = (delta) => `${delta > 0 ? '▲' : '▼'}${Math.abs(delta)}`

// Grönt om ändringen gjorde läget bättre, rött om den gjorde det sämre.
export const deltaColor = (delta, higherIsBetter) =>
  delta > 0 === higherIsBetter ? 'text-green-400' : 'text-red-400'

// Har indikatorn bytt nivå under draget? Ger nivån före och nu och ändringen som orsakade
// bytet, annars null.
export function levelShift(indicator, turn) {
  const levelAt = (value) => indicatorLevel({ ...indicator, value })
  const turnChanges = indicator.changes.filter((change) => change.turn === turn)
  const startValue = indicator.value - turnChanges.reduce((sum, { delta }) => sum + delta, 0)
  const before = levelAt(startValue)
  const now = levelAt(indicator.value)
  if (before === now) return null

  let cause = null
  let value = startValue
  for (const change of turnChanges) {
    if (levelAt(value) !== levelAt(value + change.delta)) cause = change
    value += change.delta
  }
  return { indicator, before, now, change: cause }
}

// Mellannivån ger inget att bygga argument på. Bra och Dåligt kan bli fakta.
export const isClear = (level) => level.label !== 'Osäkert'

const factFor = (indicator, level) => `${indicator.name}: ${level.label.toLowerCase()} läge`

export const suggestedFact = ({ indicator, now }) => factFor(indicator, now)

// Säger faktumet en annan nivå än den indikatorn har nu? Gäller bara förslag som inte har
// skrivits om, eftersom appen inte minns vilket faktum som hör till vilken indikator.
export const contradicts = (fact, indicator) =>
  LEVELS.some(
    (level) => level !== indicatorLevel(indicator) && fact.text === factFor(indicator, level),
  )
