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

// En ändring som pil och siffra: ▲1 eller ▼2.
export const formatDelta = (delta) => `${delta > 0 ? '▲' : '▼'}${Math.abs(delta)}`

// Grönt om ändringen gjorde läget bättre, rött om den gjorde det sämre.
export const deltaColor = (delta, higherIsBetter) =>
  delta > 0 === higherIsBetter ? 'text-green-400' : 'text-red-400'
