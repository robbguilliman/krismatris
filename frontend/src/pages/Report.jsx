import { useEffect, useState } from 'react'
import { getReport, updateScenario } from '../api.js'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import IndicatorReport from '../components/IndicatorReport.jsx'
import InsightReport from '../components/InsightReport.jsx'
import Map from '../components/Map.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationReport from '../components/SituationReport.jsx'
import TurnActions from '../components/TurnActions.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import { withLabels } from '../components/moveLabels.js'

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
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar analys'}</p>
  }

  const { scenario, actors, turns, tokens, facts, indicators } = report
  // Ett drag kan ha insikter utan att något annat har hänt.
  const playedTurns = turns.filter(({ actions, cards }) => actions.length + cards.length > 0)

  return (
    <main className="space-y-8">
      <SituationBar label="AAR" scenario={scenario}>
        <a
          href={`#/scenarios/${scenarioId}`}
          className="font-mono text-sm text-accent underline underline-offset-4"
        >
          Tillbaka till spelet
        </a>
      </SituationBar>

      <InsightReport turns={turns} actors={actors} />

      <section>
        <SectionTitle>Utfall per aktör</SectionTitle>
        {actors.length === 0 && <p className="text-muted">Inga aktörer.</p>}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {actors.map((actor) => (
            <div
              key={actor.id}
              className="actor-surface p-4"
              style={{ '--actor': actor.color }}
            >
              <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
              <p className="mt-1 text-sm text-muted">{actor.goal}</p>
              <p className="mt-3 flex flex-wrap gap-x-4 font-mono text-lg font-bold">
                <span className="text-green-400">Lyckade: {actor.successes}</span>
                <span className="text-red-400">Misslyckade: {actor.failures}</span>
              </p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <SectionTitle>Händelseförlopp</SectionTitle>
        {playedTurns.length === 0 && <p className="text-muted">Inga handlingar än.</p>}
        <ol className="space-y-6">
          {playedTurns.map(({ turn, actions, cards, moves }) => (
            <TurnActions
              key={turn}
              turn={turn}
              actors={actors}
              actions={actions}
              cards={cards}
              moves={withLabels(moves, tokens)}
              facts={facts}
              indicators={indicators}
            />
          ))}
        </ol>
      </section>

      <IndicatorReport turns={turns} indicators={indicators} actors={actors} />

      <SituationReport turns={turns} facts={facts} actors={actors} />

      {tokens.length > 0 && (
        <section className="max-w-4xl">
          <SectionTitle>Kartans läge</SectionTitle>
          <Map tokens={tokens} actors={actors} />
        </section>
      )}

      <section>
        <SectionTitle>Slutsatser</SectionTitle>
        <ConclusionsForm
          conclusions={scenario.conclusions}
          onSave={(conclusions) => updateScenario(scenarioId, { conclusions })}
        />
      </section>
    </main>
  )
}

export default Report
