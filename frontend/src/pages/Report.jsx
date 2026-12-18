import { useEffect, useState } from 'react'
import { getReport, updateScenario } from '../api.js'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import SituationBar from '../components/SituationBar.jsx'
import TurnActions from '../components/TurnActions.jsx'

// Efterhandsanalys (AAR, After Action Review).
function Report({ scenarioId }) {
  const [report, setReport] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)

  useEffect(() => {
    getReport(scenarioId)
      .then(setReport)
      .catch((err) => setError(err.message))
  }, [scenarioId])

  if (!report) {
    return <p className={error ? 'text-red-400' : 'text-neutral-300'}>{error ?? 'Hämtar analys'}</p>
  }

  const { scenario, actors, turns } = report

  return (
    <main className="space-y-8">
      <SituationBar label="AAR" scenario={scenario}>
        <a
          href={`#/scenarios/${scenarioId}`}
          className="font-mono text-sm text-neutral-200 underline underline-offset-4"
        >
          Tillbaka till spelet
        </a>
      </SituationBar>

      <section>
        <h2 className="mb-4 border-b border-neutral-700 pb-2 font-mono text-xl font-bold">Utfall per aktör</h2>
        {actors.length === 0 && <p className="text-neutral-300">Inga aktörer.</p>}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {actors.map((actor) => (
            <div
              key={actor.id}
              className="rounded border border-l-8 border-neutral-800 bg-neutral-900 p-4"
              style={{ borderLeftColor: actor.color }}
            >
              <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
              <p className="mt-1 text-sm text-neutral-300">{actor.goal}</p>
              <p className="mt-3 flex flex-wrap gap-x-4 font-mono text-lg font-bold">
                <span className="text-green-400">Lyckade: {actor.successes}</span>
                <span className="text-red-400">Misslyckade: {actor.failures}</span>
              </p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-4 border-b border-neutral-700 pb-2 font-mono text-xl font-bold">Händelseförlopp</h2>
        {turns.length === 0 && <p className="text-neutral-300">Inga handlingar än.</p>}
        <ol className="space-y-6">
          {turns.map(({ turn, actions }) => (
            <TurnActions key={turn} turn={turn} actors={actors} actions={actions} />
          ))}
        </ol>
      </section>

      <section>
        <h2 className="mb-4 border-b border-neutral-700 pb-2 font-mono text-xl font-bold">Slutsatser</h2>
        <ConclusionsForm
          conclusions={scenario.conclusions}
          onSave={(conclusions) => updateScenario(scenarioId, { conclusions })}
        />
      </section>
    </main>
  )
}

export default Report
