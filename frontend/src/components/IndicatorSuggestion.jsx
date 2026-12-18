import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import FactForm from './FactForm.jsx'
import { isClear, suggestedFact } from './indicatorLevel.js'

// När en indikator har bytt nivå: förslag på ett nytt faktum, och på att upphäva gamla.
// Spelledaren bestämmer. shift kommer från levelShift. facts är fakta som gällde före draget.
function IndicatorSuggestion({ shift, facts, onAdd, onRevoke, onDone }) {
  const { indicator, before, now } = shift

  async function handleAdd(text) {
    const saved = await onAdd(text)
    if (saved && !isClear(before)) onDone()
    return saved
  }

  return (
    <section
      aria-label={`Förslag: ${indicator.name}`}
      className="space-y-3 border border-accent bg-panel p-3"
    >
      <p>
        <strong>{indicator.name}</strong> har gått från {before.label} till{' '}
        <strong className={now.text}>{now.label}</strong>.
      </p>
      {isClear(now) && (
        <FactForm
          label="Gör det till ett faktum, så kan alla bygga argument på det"
          initialText={suggestedFact(shift)}
          onAdd={handleAdd}
        />
      )}
      {isClear(before) && facts.length > 0 && (
        <div>
          <p className="text-sm text-muted">Stämmer de här fortfarande?</p>
          <ul className="mt-1 space-y-1">
            {facts.map((fact) => (
              <li key={fact.id} className="wrap-anywhere">
                {fact.text}{' '}
                <ConfirmButton
                  label="Upphäv"
                  confirmLabel="Ja, upphäv"
                  onConfirm={() => onRevoke(fact.id)}
                />
              </li>
            ))}
          </ul>
        </div>
      )}
      <Button secondary type="button" onClick={onDone}>
        {isClear(before) ? 'Klar' : 'Hoppa över'}
      </Button>
    </section>
  )
}

export default IndicatorSuggestion
