import { useEffect, useState } from 'react'
import { createAction, createActor, getScenario, updateAction } from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'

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
  const turnOpen = turnActions.every((action) => action.roll === null)

  return (
    <main className="space-y-8">
      <section>
        <p className="font-mono text-sm text-neutral-400">Drag {scenario.current_turn}</p>
        <h1 className="font-mono text-2xl">{scenario.title}</h1>
        {scenario.question && <p className="mt-2 text-lg">{scenario.question}</p>}
        {scenario.background && (
          <p className="mt-2 max-w-3xl whitespace-pre-line text-neutral-400">{scenario.background}</p>
        )}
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
              key={actor.id}
              actor={actor}
              actions={turnActions.filter((action) => action.actor_id === actor.id)}
              turnOpen={turnOpen}
              onCreateAction={(action) => runAndReload(() => createAction(scenarioId, action))}
              onUpdateAction={(id, changes) => runAndReload(() => updateAction(id, changes))}
            />
          ))}
        </div>
      </section>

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
