import ActionCard from './ActionCard.jsx'

// Alla handlingar i ett drag. Utan onUpdateAction går de bara att läsa.
function TurnActions({ turn, actors, actions, onUpdateAction }) {
  const actorOf = (action) => actors.find((actor) => actor.id === action.actor_id)

  return (
    <li>
      <h3 className="mb-2 font-mono text-neutral-400">Drag {turn}</h3>
      <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4">
        {actions.map((action) => (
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
  )
}

export default TurnActions
