import ActionCard from './ActionCard.jsx'
import EventCard from './EventCard.jsx'
import GmEvents from './GmEvents.jsx'
import MoveList from './MoveList.jsx'

// Händelsekort, spelledarhändelser, handlingar och förflyttningar i ett drag. Utan onUpdateAction och
// onAddInsight går de bara att läsa.
function TurnActions({
  turn,
  turnLabel = '',
  actors,
  actions,
  cards,
  events,
  moves,
  facts,
  indicators,
  onUpdateAction,
  onAddInsight,
}) {
  const actorOf = (action) => actors.find((actor) => actor.id === action.actor_id)

  return (
    <li className="@container">
      <h3 className="mb-3 font-mono text-lg font-bold">
        Drag {turn}
        {turnLabel && <span className="font-normal text-accent"> · {turnLabel}</span>}
      </h3>
      {cards.length > 0 && (
        <div className="mb-4 flex flex-wrap gap-4">
          {cards.map((card) => (
            <EventCard key={card.id} card={card} actors={actors} />
          ))}
        </div>
      )}
      {events.length > 0 && (
        <div className="mb-4 max-w-4xl">
          <GmEvents events={events} />
        </div>
      )}
      <div className="grid items-start gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
        {actions.map((action) => (
          <div
            key={action.id}
            id={`action-${action.id}`} // länkarna i InsightReport leder hit
            tabIndex={-1}
            className="space-y-2 border-l-8 pl-3 focus:outline-2 focus:outline-offset-4 focus:outline-accent"
            style={{ borderLeftColor: actorOf(action).color, '--actor': actorOf(action).color }}
          >
            <p className="font-mono font-bold">{actorOf(action).name}</p>
            <ActionCard
              action={action}
              actors={actors}
              turnActions={actions}
              canAdjudicate
              capabilities={actorOf(action).capabilities}
              moves={moves.filter((move) => move.action_id === action.id)}
              facts={facts}
              indicators={indicators}
              tools={{ onUpdate: onUpdateAction, onAddInsight }}
            />
          </div>
        ))}
      </div>
      <div className="mt-4">
        <MoveList
          title="Övriga förflyttningar"
          moves={moves.filter((move) => move.action_id === null)}
        />
      </div>
    </li>
  )
}

export default TurnActions
