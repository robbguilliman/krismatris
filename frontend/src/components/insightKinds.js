// Insikternas typer, i den ordning de visas. value är samma som i backend.
export const INSIGHT_KINDS = [
  { value: 'insikt', label: 'Insikt', plural: 'Insikter' },
  { value: 'risk', label: 'Risk', plural: 'Risker' },
  { value: 'fråga', label: 'Fråga', plural: 'Frågor' },
]

export const MAX_INSIGHT = 200 // tecken, samma gräns som i backend

export const kindLabel = (value) => INSIGHT_KINDS.find((kind) => kind.value === value).label
