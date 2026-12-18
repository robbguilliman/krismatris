import { useEffect, useState } from 'react'
import {
  adjudicateAction,
  createAction,
  createActor,
  getScenario,
  nextTurn,
  updateAction,
} from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStatus from '../components/TurnStatus.jsx'

const MIN_ACTORS = 2
const MAX_ACTORS = 4

function ScenarioView({ scenarioId }) {
  const [scenario, setScenario] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)

  useEffect(() => {
    getScenario(scenarioId)
      .then(setScenario)
      .catch((err) => setError(err.message))
  }, [scenarioId])

  // Gör en ändring och hämtar sedan scenariot på nytt, så att vyn visar det som är sparat.
  async function runAndReload(change) {
    setError(null)
    try {
      await change()
      setScenario(await getScenario(scenarioId))
      return true
    } catch (err) {
      setError(err.message)
      return false
    }
  }

  if (!scenario) {
    return <p className={error ? 'text-red-400' : 'text-neutral-400'}>{error ?? 'Hämtar scenario'}</p>
  }

  const turnActions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  const pastActions = scenario.actions.filter((action) => action.turn < scenario.current_turn)
  const turnOpen = turnActions.every((action) => action.roll === null)
  const canAdjudicate =
    scenario.actors.length >= MIN_ACTORS &&
    scenario.actors.every((actor) => turnActions.some((action) => action.actor_id === actor.id))

  const handleUpdateAction = (id, changes) => runAndReload(() => updateAction(id, changes))

  return (
    <main className="space-y-8">
      <section>
        <p className="font-mono text-sm text-neutral-400">Drag {scenario.current_turn}</p>
        <h1 className="font-mono text-2xl">{scenario.title}</h1>
        {scenario.question && <p className="mt-2 text-lg">{scenario.question}</p>}
        {scenario.background && (
          <p className="mt-2 max-w-3xl whitespace-pre-line text-neutral-400">{scenario.background}</p>
        )}
        <a
          href={`#/scenarios/${scenarioId}/report`}
          className="mt-3 inline-block text-sm text-neutral-300 underline"
        >
          Visa efterhandsanalys (AAR)
        </a>
      </section>

      {error && <p className="text-red-400">{error}</p>}

      <section>
        <h2 className="mb-3 font-mono text-lg">Aktörer</h2>
        {scenario.actors.length === 0 && (
          <p className="text-neutral-400">Inga aktörer än. Det behövs minst två.</p>
        )}
        <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4">
          {scenario.actors.map((actor) => (
            <ActorColumn
              key={`${actor.id}-${scenario.current_turn}`} // nytt drag ger tomma formulär
              actor={actor}
              actions={turnActions.filter((action) => action.actor_id === actor.id)}
              turnOpen={turnOpen}
              canAdjudicate={canAdjudicate}
              onCreateAction={(action) => runAndReload(() => createAction(scenarioId, action))}
              onUpdateAction={handleUpdateAction}
              onAdjudicate={(id, strong) => runAndReload(() => adjudicateAction(id, strong))}
            />
          ))}
        </div>
      </section>

      <TurnStatus
        actors={scenario.actors}
        turnActions={turnActions}
        onNextTurn={() => runAndReload(() => nextTurn(scenarioId))}
      />

      <Timeline
        actors={scenario.actors}
        actions={pastActions}
        onUpdateAction={handleUpdateAction}
      />

      {scenario.actors.length < MAX_ACTORS && turnOpen && (
        <ActorForm
          usedColors={scenario.actors.map((actor) => actor.color)}
          onAdd={(actor) => runAndReload(() => createActor(scenarioId, actor))}
        />
      )}
    </main>
  )
}

export default ScenarioView
