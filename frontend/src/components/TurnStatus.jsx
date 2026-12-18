import Button from './Button.jsx'

const MIN_ACTORS = 2

// Talar om vad som återstår i draget. Knappen går att trycka på när allt är avgjort.
function TurnStatus({ actors, turnActions, onNextTurn }) {
  const namesOf = (actorIds) =>
    actors
      .filter((actor) => actorIds.has(actor.id))
      .map((actor) => actor.name)
      .join(', ')

  const readyIds = new Set(turnActions.map((action) => action.actor_id))
  const missingIds = new Set(actors.map((actor) => actor.id).filter((id) => !readyIds.has(id)))
  const idsWhere = (test) => new Set(turnActions.filter(test).map((action) => action.actor_id))
  const pendingIds = idsWhere((action) => action.roll === null)
  const untoldIds = idsWhere((action) => !action.narrative)

  const decided = turnActions.filter((action) => action.roll !== null).length
  const total = turnActions.length + missingIds.size // den som saknar handling räknas också

  let done = false
  let message
  if (actors.length < MIN_ACTORS) {
    message = 'Det behövs minst två aktörer.'
  } else if (missingIds.size > 0) {
    message = `Väntar på handling från: ${namesOf(missingIds)}`
  } else if (decided === 0 && turnActions.some((action) => !action.counter_arguments)) {
    message = 'Alla har lagt sina handlingar. Gå igenom motargumenten innan ni avgör.'
  } else if (pendingIds.size > 0) {
    message = `Kvar att avgöra: ${namesOf(pendingIds)}`
  } else {
    done = true
    message =
      untoldIds.size > 0
        ? `Alla handlingar är avgjorda. Berättelse saknas för: ${namesOf(untoldIds)}`
        : 'Alla handlingar är avgjorda.'
  }

  return (
    <div className="panel flex flex-wrap items-center gap-x-6 gap-y-3 p-5">
      <Button disabled={!done} onClick={onNextTurn}>
        Nästa drag
      </Button>
      <div className="min-w-0 flex-1 space-y-2">
        <p className="text-lg">{message}</p>
        {total > 0 && (
          <div className="flex items-center gap-3">
            <div className="flex h-2 flex-1 gap-1" aria-hidden="true">
              {Array.from({ length: total }, (_, index) => (
                <span key={index} className={`flex-1 ${index < decided ? 'bg-accent' : 'bg-line'}`} />
              ))}
            </div>
            <p className="font-mono text-sm text-muted">
              {decided} av {total} avgjorda
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

export default TurnStatus
