// Brickor för de fakta som argumenten bygger på. facts är bara de som gäller.
function FactPicker({ facts, chosenIds, onChange }) {
  const toggle = (id) =>
    onChange(
      chosenIds.includes(id) ? chosenIds.filter((chosen) => chosen !== id) : [...chosenIds, id],
    )

  return (
    <fieldset>
      <legend className="mb-1 text-sm text-muted">Stöds av fakta</legend>
      <p className="mb-2 text-sm text-muted">
        Använd faktumet i Argument för och välj det här. Valet ger inget plus i sig. Spelledaren
        bedömer argumentet före slaget.
      </p>
      <div className="flex max-h-72 flex-wrap gap-2 overflow-y-auto p-0.5">
        {facts.map((fact) => {
          const chosen = chosenIds.includes(fact.id)
          return (
            <button
              key={fact.id}
              type="button"
              aria-pressed={chosen}
              onClick={() => toggle(fact.id)}
              className={`border-2 px-2 py-1 text-left leading-tight wrap-anywhere ${
                chosen
                  ? 'border-accent bg-accent font-bold text-night'
                  : 'border-line bg-night hover:border-accent'
              }`}
            >
              {fact.text}
            </button>
          )
        })}
      </div>
    </fieldset>
  )
}

export default FactPicker
