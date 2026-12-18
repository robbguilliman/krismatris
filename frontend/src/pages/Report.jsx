import { useEffect, useState } from 'react'
import { getReport, updateScenario } from '../api.js'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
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
    return <p className={error ? 'text-red-400' : 'text-neutral-400'}>{error ?? 'Hämtar analys'}</p>
  }

  const { scenario, actors, turns } = report

  return (
    <main className="space-y-8">
      <section>
        <a href={`#/scenarios/${scenarioId}`} className="text-sm text-neutral-400 underline">
          Tillbaka till spelet
        </a>
        <p className="mt-4 font-mono text-sm text-neutral-400">Efterhandsanalys (AAR)</p>
        <h1 className="font-mono text-2xl">{scenario.title}</h1>
        {scenario.question && <p className="mt-2 text-lg">{scenario.question}</p>}
        {scenario.background && (
          <p className="mt-2 max-w-3xl whitespace-pre-line text-neutral-400">{scenario.background}</p>
        )}
      </section>

      <section>
        <h2 className="mb-3 font-mono text-lg">Utfall per aktör</h2>
        {actors.length === 0 && <p className="text-neutral-400">Inga aktörer.</p>}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {actors.map((actor) => (
            <div
              key={actor.id}
              className="rounded border border-l-4 border-neutral-800 bg-neutral-900 p-4"
              style={{ borderLeftColor: actor.color }}
            >
              <h3 className="font-mono text-lg">{actor.name}</h3>
              <p className="mt-1 text-sm text-neutral-400">{actor.goal}</p>
              <p className="mt-3 flex gap-4 font-mono">
                <span className="text-green-400">Lyckade: {actor.successes}</span>
                <span className="text-red-400">Misslyckade: {actor.failures}</span>
              </p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-3 font-mono text-lg">Händelseförlopp</h2>
        {turns.length === 0 && <p className="text-neutral-400">Inga handlingar än.</p>}
        <ol className="space-y-6">
          {turns.map(({ turn, actions }) => (
            <TurnActions key={turn} turn={turn} actors={actors} actions={actions} />
          ))}
        </ol>
      </section>

      <section>
        <h2 className="mb-3 font-mono text-lg">Slutsatser</h2>
        <ConclusionsForm
          conclusions={scenario.conclusions}
          onSave={(conclusions) => updateScenario(scenarioId, { conclusions })}
        />
      </section>
    </main>
  )
}

export default Report
