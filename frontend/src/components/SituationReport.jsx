import SectionTitle from './SectionTitle.jsx'

// Hur läget ändrades: startläget, nya och upphävda fakta per drag, och slutläget.
// turns och facts kommer från rapporten.
function SituationReport({ turns, facts, actors }) {
  if (facts.length === 0) return null

  const actions = turns.flatMap((turn) => turn.actions)
  const changedTurns = turns.filter(
    ({ new_facts, revoked_facts }) => new_facts.length + revoked_facts.length > 0,
  )

  // Vem som låg bakom ändringen.
  function sourceLabel(actionId) {
    const action = actions.find((item) => item.id === actionId)
    return action
      ? actors.find((actor) => actor.id === action.actor_id).name
      : 'Spelledaren'
  }

  const row = (fact, sign, actionId) => (
    <li key={`${sign}${fact.id}`} className="flex gap-3">
      <span className={`font-mono font-bold ${sign === '+' ? 'text-green-400' : 'text-red-400'}`}>
        {sign}
        <span className="sr-only">{sign === '+' ? ' Nytt:' : ' Upphävt:'}</span>
      </span>
      <span className="min-w-0 wrap-anywhere">
        {fact.text} <span className="text-sm text-muted">({sourceLabel(actionId)})</span>
      </span>
    </li>
  )

  const list = (title, items) => (
    <div className="panel p-4">
      <h3 className="font-mono text-lg font-bold text-accent">{title}</h3>
      {items.length === 0 && <p className="mt-2 text-muted">Inga fakta.</p>}
      <ul className="mt-2 list-disc space-y-1 pl-5 text-lg wrap-anywhere">
        {items.map((fact) => (
          <li key={fact.id}>{fact.text}</li>
        ))}
      </ul>
    </div>
  )

  return (
    <section className="max-w-5xl">
      <SectionTitle>Lägets utveckling</SectionTitle>
      <div className="space-y-4">
        {list(
          'Startläge',
          facts.filter((fact) => fact.created_turn === 0),
        )}
        {changedTurns.map(({ turn, new_facts, revoked_facts }) => (
          <div key={turn} className="border-l-2 border-line pl-4">
            <h3 className="font-mono text-lg font-bold">Drag {turn}</h3>
            <ul className="mt-1 space-y-1 text-lg">
              {new_facts.map((fact) => row(fact, '+', fact.source_action_id))}
              {revoked_facts.map((fact) => row(fact, '−', fact.revoked_by_action_id))}
            </ul>
          </div>
        ))}
        {list(
          'Slutläge',
          facts.filter((fact) => fact.revoked_turn === null),
        )}
      </div>
    </section>
  )
}

export default SituationReport
