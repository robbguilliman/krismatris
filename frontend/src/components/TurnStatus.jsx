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

  let done = false
  let message
  if (actors.length < MIN_ACTORS) {
    message = 'Det behövs minst två aktörer.'
  } else if (missingIds.size > 0) {
    message = `Väntar på handling från: ${namesOf(missingIds)}`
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
    <div className="flex flex-wrap items-center gap-4 rounded border border-neutral-700 bg-neutral-900 p-4">
      <Button disabled={!done} onClick={onNextTurn}>
        Nästa drag
      </Button>
      <p className="text-lg">{message}</p>
    </div>
  )
}

export default TurnStatus
