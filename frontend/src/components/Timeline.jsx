import ActionCard from './ActionCard.jsx'

// Avslutade drag, det senaste först.
function Timeline({ actors, actions, onUpdateAction }) {
  const turns = [...new Set(actions.map((action) => action.turn))].sort((a, b) => b - a)
  const actorOf = (action) => actors.find((actor) => actor.id === action.actor_id)

  return (
    <section>
      <h2 className="mb-3 font-mono text-lg">Tidslinje</h2>
      {turns.length === 0 && <p className="text-neutral-400">Inga avslutade drag än.</p>}
      <ol className="space-y-6">
        {turns.map((turn) => (
          <li key={turn}>
            <h3 className="mb-2 font-mono text-neutral-400">Drag {turn}</h3>
            <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4">
              {actions
                .filter((action) => action.turn === turn)
                .map((action) => (
                  <div
                    key={action.id}
                    className="space-y-2 border-l-4 pl-3"
                    style={{ borderLeftColor: actorOf(action).color }}
                  >
                    <p className="font-mono">{actorOf(action).name}</p>
                    <ActionCard action={action} onUpdate={onUpdateAction} />
                  </div>
                ))}
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}

export default Timeline
