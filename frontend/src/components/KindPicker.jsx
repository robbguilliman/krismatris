import { INSIGHT_KINDS } from './insightKinds.js'

// Väljer om insikten är en insikt, en risk eller en fråga.
function KindPicker({ value, onPick }) {
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Typ">
      {INSIGHT_KINDS.map((kind) => (
        <button
          key={kind.value}
          type="button"
          aria-pressed={kind.value === value}
          onClick={() => onPick(kind.value)}
          className={`border-2 px-3 py-1 ${
            kind.value === value
              ? 'border-accent bg-accent font-bold text-night'
              : 'border-line bg-night hover:border-accent'
          }`}
        >
          {kind.label}
        </button>
      ))}
    </div>
  )
}

export default KindPicker
