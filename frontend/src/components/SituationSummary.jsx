import Feature from './Feature.jsx'
import { indicatorLevel } from './indicatorLevel.js'

function Part({ title, onChange, children }) {
  return (
    <section aria-label={title} className="min-w-0 flex-1 basis-40">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="font-mono font-bold">{title}</h2>
        <button
          type="button"
          aria-label={`Ändra: ${title}`}
          onClick={onChange}
          className="font-mono text-sm text-accent underline underline-offset-4"
        >
          Ändra
        </button>
      </div>
      {children}
    </section>
  )
}

// Läget i korthet, bredvid draget. Allt som går att ändra finns bakom Ändra.
function SituationSummary({ scenario, onFacts, onIndicators }) {
  const facts = scenario.facts
    .filter((fact) => fact.revoked_turn === null)
    .sort((a, b) => b.created_turn - a.created_turn || a.id - b.id)

  return (
    <div className="flex flex-wrap gap-x-5 gap-y-4 empty:hidden">
      <Feature name="facts">
        <Part title="Läget" onChange={onFacts}>
          {facts.length === 0 && <p className="text-sm text-muted">Inga fakta än.</p>}
          <ul className="space-y-1.5 text-sm leading-snug">
            {facts.map((fact) => (
              <li key={fact.id} className="border-l-2 border-line pl-2 wrap-anywhere">
                {fact.created_turn === scenario.current_turn && (
                  <strong className="mr-1 bg-accent px-1 font-mono text-xs text-night">NY</strong>
                )}
                {fact.text}
              </li>
            ))}
          </ul>
        </Part>
      </Feature>
      <Feature name="indicators">
        <Part title="Indikatorer" onChange={onIndicators}>
          {scenario.indicators.length === 0 && <p className="text-sm text-muted">Inga än.</p>}
          <ul className="space-y-1.5 text-sm leading-snug">
            {scenario.indicators.map((indicator) => {
              const level = indicatorLevel(indicator)
              return (
                <li key={indicator.id}>
                  <p className="wrap-anywhere">{indicator.name}</p>
                  <p className="font-mono">
                    <strong className="text-base">
                      {indicator.value}/{indicator.max_value}
                    </strong>{' '}
                    <span className={`font-bold ${level.text}`}>{level.label}</span>
                  </p>
                </li>
              )
            })}
          </ul>
        </Part>
      </Feature>
    </div>
  )
}

export default SituationSummary
