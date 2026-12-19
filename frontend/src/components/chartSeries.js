// En färg och en streckning per indikator, alltid i samma ordning. Färgerna är skilda från
// aktörernas och från bra/dåligt, och går att skilja åt för färgblinda. Samma val finns i SERIES i
// backend/deck_export.py.
export const SERIES = [
  { color: '#9085e9', dash: undefined },
  { color: '#dd7a30', dash: '12 7' },
  { color: '#d55181', dash: '3 7' },
]

// Var namnen till höger om linjerna ska stå. Slutar två linjer nära varandra flyttas namnen isär.
// ends är linjernas sluthöjder, bottom är den lägsta tillåtna och gap är minsta avståndet.
export function placeLabels(ends, bottom, gap) {
  const placed = ends.map((y, index) => ({ y, index })).sort((a, b) => a.y - b.y)
  for (let i = 1; i < placed.length; i++) {
    placed[i].y = Math.max(placed[i].y, placed[i - 1].y + gap)
  }
  const overflow = Math.max(0, placed.at(-1).y - bottom)
  return placed
    .map((label) => ({ ...label, y: label.y - overflow }))
    .sort((a, b) => a.index - b.index)
}
