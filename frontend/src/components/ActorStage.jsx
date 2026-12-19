import { useRef } from 'react'
import Button from './Button.jsx'
import StatusLamp from './StatusLamp.jsx'

// En aktör i taget, med en rad för att välja vem. De andra är dolda men finns kvar, så att text
// och val som inte är sparade inte försvinner.
// actionsOf(actor) ger aktörens handlingar i draget. children(actor) ritar aktören.
function ActorStage({ actors, actionsOf, revealed, pickedId, onPick, children }) {
  const topRef = useRef(null)
  const shown = actors.find((actor) => actor.id === pickedId) ?? actors[0]

  // Före avslöjandet är en aktör klar när den har lämnat in, sedan när allt är avgjort.
  const isDone = (actor) => {
    const actions = actionsOf(actor)
    return actions.length > 0 && (!revealed || actions.every(({ success }) => success !== null))
  }
  const index = actors.indexOf(shown)
  const following = [...actors.slice(index + 1), ...actors.slice(0, index)]
  const next = following.find((actor) => !isDone(actor))

  function handleNext() {
    onPick(next.id)
    topRef.current.scrollIntoView({ block: 'start' })
  }

  return (
    <div ref={topRef} className="space-y-4">
      <div role="group" aria-label="Välj aktör" className="grid grid-cols-2 gap-2 @2xl:grid-cols-4">
        {actors.map((actor) => (
          <button
            key={actor.id}
            type="button"
            aria-pressed={actor === shown}
            onClick={() => onPick(actor.id)}
            style={{ borderTopColor: actor.color }}
            className={`min-w-0 border border-t-6 px-2 py-2 text-left hover:bg-line/60 ${
              actor === shown ? 'border-accent bg-line' : 'border-line bg-panel'
            }`}
          >
            <span className="block font-mono text-sm leading-tight font-bold tracking-tight wrap-anywhere">
              {actor.name}
            </span>
            <StatusLamp actions={actionsOf(actor)} />
          </button>
        ))}
      </div>
      {actors.map((actor) => (
        <div key={actor.id} hidden={actor !== shown} data-actor-panel>
          {children(actor)}
        </div>
      ))}
      {next && (
        <div className="text-right">
          <Button type="button" secondary={!isDone(shown)} onClick={handleNext}>
            Nästa: {next.name} →
          </Button>
        </div>
      )}
    </div>
  )
}

export default ActorStage
