import { useEffect, useState } from 'react'
import { getAiStatus, getReport, revealGoals, updateGoalResult, updateScenario } from '../api.js'
import { AiContext } from '../aiContext.js'
import AnalysisPanel from '../components/AnalysisPanel.jsx'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import ConfirmButton from '../components/ConfirmButton.jsx'
import DeckPanel from '../components/DeckPanel.jsx'
import Feature from '../components/Feature.jsx'
import GoalResult from '../components/GoalResult.jsx'
import FinishRun from '../components/FinishRun.jsx'
import IndicatorReport from '../components/IndicatorReport.jsx'
import InsightReport from '../components/InsightReport.jsx'
import InterventionReport from '../components/InterventionReport.jsx'
import LessonsPanel from '../components/LessonsPanel.jsx'
import Map from '../components/Map.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationReport from '../components/SituationReport.jsx'
import TurnActions from '../components/TurnActions.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import { ModeContext, isOn } from '../features.js'
import { withLabels } from '../components/moveLabels.js'

// Efterhandsanalys (AAR, After Action Review).
function Report({ scenarioId }) {
  const [report, setReport] = useState(null) // null = inte hämtat än
  const [aiStatus, setAiStatus] = useState(null) // bara till AI-analysen
  const [error, setError] = useState(null)

  useEffect(() => {
    getReport(scenarioId)
      .then(setReport)
      .catch((err) => setError(err.message))
    // Utan svaret saknas bara AI-rutan, resten av analysen fungerar.
    getAiStatus(scenarioId).then(setAiStatus, () => {})
  }, [scenarioId])

  const refreshAi = () => getAiStatus(scenarioId).then(setAiStatus, () => {})

  // Gör en ändring och hämtar rapporten på nytt.
  async function runAndReload(change) {
    setError(null)
    try {
      await change()
      setReport(await getReport(scenarioId))
    } catch (err) {
      setError(err.message)
    }
  }

  if (!report) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar analys'}</p>
  }

  const { scenario, actors, turns, tokens, zones, facts, indicators } = report
  // Ett drag kan ha insikter utan att något annat har hänt.
  const playedTurns = turns.filter(
    ({ actions, cards, events }) => actions.length + cards.length + events.length > 0,
  )

  return (
    <ModeContext value={scenario.mode}>
      <main className="space-y-8">
        <SituationBar label="AAR" scenario={scenario}>
          <a
            href={`#/scenarios/${scenarioId}`}
            className="font-mono text-sm text-accent underline underline-offset-4"
          >
            Tillbaka till spelet
          </a>
        </SituationBar>

        <Feature name="insights">
          <InsightReport turns={turns} actors={actors} />
        </Feature>

        <section>
          <SectionTitle>Utfall per aktör</SectionTitle>
          {report.has_secret_goals && !scenario.goals_revealed && (
            <p className="mb-4">
              Aktörerna har dolda mål.{' '}
              <ConfirmButton
                label="Avslöja dolda mål"
                confirmLabel="Ja, avslöja för alla"
                note={`Målen visas då även på projektorn${isOn(scenario, 'hidden_tokens') ? ', och dolda markörer visas i analysen' : ''}. Bara en nollställning döljer dem igen.`}
                onConfirm={() => runAndReload(() => revealGoals(scenarioId))}
              />
            </p>
          )}
          {error && <p className="mb-4 text-red-400">{error}</p>}
          {actors.length === 0 && <p className="text-muted">Inga aktörer.</p>}
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {actors.map((actor) => (
              <div
                key={actor.id}
                className="actor-surface p-4"
                style={{ '--actor': actor.color }}
              >
                <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
                {actor.gm_controlled && (
                  <p className="text-sm text-accent">Styrdes av spelledaren</p>
                )}
                <p className="mt-1 text-sm text-muted">{actor.goal}</p>
                <p className="mt-3 flex flex-wrap gap-x-4 font-mono text-lg font-bold">
                  <span className="text-green-400">Lyckade: {actor.successes}</span>
                  <span className="text-red-400">Misslyckade: {actor.failures}</span>
                </p>
                {actor.secret_goal && (
                  <GoalResult
                    actor={actor}
                    onChange={(result) => runAndReload(() => updateGoalResult(actor.id, result))}
                  />
                )}
              </div>
            ))}
          </div>
        </section>

        <section>
          <SectionTitle>Händelseförlopp</SectionTitle>
          {playedTurns.length === 0 && <p className="text-muted">Inga handlingar än.</p>}
          <ol className="space-y-6">
            {playedTurns.map(({ turn, actions, cards, events, moves }) => (
              <TurnActions
                key={turn}
                turn={turn}
                actors={actors}
                actions={actions}
                cards={cards}
                events={events}
                moves={withLabels(moves, tokens)}
                facts={facts}
                indicators={indicators}
              />
            ))}
          </ol>
        </section>

        <InterventionReport
          interventions={report.interventions}
          turns={turns}
          actors={actors}
        />

        <Feature name="indicators">
          <IndicatorReport turns={turns} indicators={indicators} actors={actors} />
        </Feature>

        <Feature name="facts">
          <SituationReport turns={turns} facts={facts} actors={actors} />
        </Feature>

        {tokens.length > 0 && (
          <section className="max-w-4xl">
            <SectionTitle>Kartans läge</SectionTitle>
            <Map
              tokens={tokens}
              actors={actors}
              zones={zones}
              mapTemplate={scenario.map_template}
            />
          </section>
        )}

        <section>
          <SectionTitle>Slutsatser</SectionTitle>
          <ConclusionsForm
            label="Vad säger spelet om analysfrågan?"
            button="Spara slutsatser"
            conclusions={scenario.conclusions}
            onSave={(conclusions) => updateScenario(scenarioId, { conclusions })}
          >
            {(text, addLine) =>
              aiStatus?.lessons && (
                <LessonsPanel lessons={aiStatus.lessons} conclusions={text} onAdd={addLine} />
              )
            }
          </ConclusionsForm>
        </section>

        {aiStatus && (aiStatus.model !== 'none' || aiStatus.analysis.length > 0) && (
          <section>
            <SectionTitle>AI-analys</SectionTitle>
            <AiContext value={{ status: aiStatus, refresh: refreshAi }}>
              <AnalysisPanel report={report} />
            </AiContext>
          </section>
        )}

        <section>
          <SectionTitle>Presentation</SectionTitle>
          <DeckPanel
            report={report}
            hasAnalysis={Boolean(aiStatus?.analysis.some(({ status }) => status === 'godkänd'))}
          />
        </section>

        <FinishRun
          finished={scenario.status === 'finished'}
          onChange={(status) => runAndReload(() => updateScenario(scenarioId, { status }))}
        />
      </main>
    </ModeContext>
  )
}

export default Report
