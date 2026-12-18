const RESULTS = [
  { value: 'uppnått', label: 'Uppnått' },
  { value: 'delvis', label: 'Delvis' },
  { value: 'inte', label: 'Inte uppnått' },
]

// Ett avslöjat mål med spelledarens bedömning. Utan onChange går det bara att läsa.
function GoalResult({ actor, onChange }) {
  const result = RESULTS.find(({ value }) => value === actor.goal_result)

  return (
    <div className="mt-3 space-y-2 border-l-2 border-accent pl-3">
      <h4 className="font-mono text-sm text-accent">Dolt mål</h4>
      <p>{actor.secret_goal}</p>
      {!onChange && result && <p className="font-mono font-bold">{result.label}</p>}
      {onChange && (
        <div role="group" aria-label={`Bedömning: ${actor.name}`} className="flex flex-wrap gap-1">
          {RESULTS.map(({ value, label }) => {
            const chosen = value === actor.goal_result
            return (
              <button
                key={value}
                type="button"
                aria-pressed={chosen}
                onClick={() => onChange(chosen ? null : value)}
                className={`border-2 px-2 py-1 text-sm ${
                  chosen
                    ? 'border-accent bg-accent font-bold text-night'
                    : 'border-line bg-night hover:border-accent'
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default GoalResult
