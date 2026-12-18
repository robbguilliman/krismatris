import TurnActions from './TurnActions.jsx'

// Avslutade drag, det senaste först.
function Timeline({ actors, actions, onUpdateAction }) {
  const turns = [...new Set(actions.map((action) => action.turn))].sort((a, b) => b - a)

  return (
    <section>
      <h2 className="mb-3 font-mono text-lg">Tidslinje</h2>
      {turns.length === 0 && <p className="text-neutral-400">Inga avslutade drag än.</p>}
      <ol className="space-y-6">
        {turns.map((turn) => (
          <TurnActions
            key={turn}
            turn={turn}
            actors={actors}
            actions={actions.filter((action) => action.turn === turn)}
            onUpdateAction={onUpdateAction}
          />
        ))}
      </ol>
    </section>
  )
}

export default Timeline
