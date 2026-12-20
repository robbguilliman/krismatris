import StatusLamp from './StatusLamp.jsx'

// Alla aktörer och hur långt de har kommit. Ett klick visar aktören.
// actionsOf(actor) ger aktörens handlingar i draget.
function ActorList({ actors, actionsOf, shownId, onPick }) {
  return (
    <div role="group" aria-label="Välj aktör" className="grid grid-cols-2 gap-2 lg:grid-cols-1">
      {actors.map((actor) => (
        <button
          key={actor.id}
          type="button"
          aria-pressed={actor.id === shownId}
          onClick={() => onPick(actor.id)}
          style={{ borderTopColor: actor.color }}
          className={`min-w-0 border border-t-6 px-3 py-2 text-left hover:bg-line/60 ${
            actor.id === shownId ? 'border-accent bg-line' : 'border-line bg-panel'
          }`}
        >
          <span className="block font-mono text-sm leading-tight font-bold tracking-tight wrap-anywhere">
            {actor.name}
          </span>
          <StatusLamp actions={actionsOf(actor)} />
        </button>
      ))}
    </div>
  )
}

export default ActorList
