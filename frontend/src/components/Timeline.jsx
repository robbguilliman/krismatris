import TurnActions from './TurnActions.jsx'

// Avslutade drag, det senaste först.
function Timeline({ actors, actions, onUpdateAction }) {
  const turns = [...new Set(actions.map((action) => action.turn))].sort((a, b) => b - a)

  return (
    <section>
      <h2 className="mb-4 border-b border-neutral-700 pb-2 font-mono text-xl font-bold">Tidslinje</h2>
      {turns.length === 0 && <p className="text-neutral-300">Inga avslutade drag än.</p>}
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
