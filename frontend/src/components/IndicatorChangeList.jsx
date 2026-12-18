import ConfirmButton from './ConfirmButton.jsx'
import { deltaColor, formatDelta } from './indicatorLevel.js'

// Ändringar av indikatorerna, med motivering. Bara de som uppfyller filter visas.
// sourceOf(change) är valfri och ger vem som låg bakom. Utan onDelete går det bara att läsa.
function IndicatorChangeList({ indicators, filter, sourceOf, onDelete }) {
  const rows = indicators
    .flatMap((indicator) => indicator.changes.map((change) => ({ indicator, change })))
    .filter(({ change }) => filter(change))
    .sort((a, b) => a.change.id - b.change.id)

  if (rows.length === 0) return null

  return (
    <ul className="space-y-1 wrap-anywhere">
      {rows.map(({ indicator, change }) => (
        <li key={change.id}>
          <span
            className={`font-mono font-bold ${deltaColor(change.delta, indicator.higher_is_better)}`}
          >
            {formatDelta(change.delta)}
          </span>{' '}
          <strong>{indicator.name}:</strong> {change.reason}
          {sourceOf && <span className="text-sm text-muted"> ({sourceOf(change)})</span>}{' '}
          {onDelete && (
            <ConfirmButton
              label="Ta bort"
              confirmLabel="Ja, ta bort"
              onConfirm={() => onDelete(change.id)}
            />
          )}
        </li>
      ))}
    </ul>
  )
}

export default IndicatorChangeList
