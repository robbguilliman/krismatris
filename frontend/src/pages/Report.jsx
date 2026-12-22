import { useEffect, useState } from 'react'
import {
  createActionItem,
  excludeReflection,
  getAiStatus,
  getReport,
  revealGoals,
  updateGoalResult,
  updateScenario,
} from '../api.js'
import { AiContext, isAiOff } from '../aiContext.js'
import ActionItemList from '../components/ActionItemList.jsx'
import AnalysisPanel from '../components/AnalysisPanel.jsx'
import BackupRun from '../components/BackupRun.jsx'
import Closing from '../components/Closing.jsx'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import DeckPanel from '../components/DeckPanel.jsx'
import Feature from '../components/Feature.jsx'
import GoalResult from '../components/GoalResult.jsx'
import IndicatorReport from '../components/IndicatorReport.jsx'
import InsightReport from '../components/InsightReport.jsx'
import InterventionReport from '../components/InterventionReport.jsx'
import LessonsPanel from '../components/LessonsPanel.jsx'
import Map from '../components/Map.jsx'
import ReflectionReport from '../components/ReflectionReport.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationReport from '../components/SituationReport.jsx'
import TurnActions from '../components/TurnActions.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import { ModeContext } from '../features.js'
import { withLabels } from '../components/moveLabels.js'

// Efterhandsanalys (AAR, After Action Review).
function Report({ scenarioId }) {
  const [report, setReport] = useState(null) // null = inte hämtat än
  const [aiStatus, setAiStatus] = useState(null) // bara till AI-analysen
  const [unsavedConclusions, setUnsavedConclusions] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getReport(scenarioId)
      .then(setReport)
      .catch((err) => setError(err.message))
    // Utan svaret saknas bara AI-rutan, resten av analysen fungerar.
    getAiStatus(scenarioId).then(setAiStatus, () => {})
  }, [scenarioId])

  useEffect(() => {
    if (!unsavedConclusions) return undefined
    const warn = (event) => {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [unsavedConclusions])

  const refreshAi = () => getAiStatus(scenarioId).then(setAiStatus, () => {})

  // Gör en ändring och hämtar rapporten på nytt. Ett fel visas av den som anropar.
  async function changeAndReload(change) {
    await change()
    setReport(await getReport(scenarioId))
  }

  // Samma sak, men felet visas högst upp på sidan.
  async function runAndReload(change) {
    setError(null)
    try {
      await changeAndReload(change)
    } catch (err) {
      setError(err.message)
    }
  }

  const addItem = (item) => changeAndReload(() => createActionItem(scenarioId, item))

  if (!report) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar analys'}</p>
  }

  const { scenario, actors, turns, tokens, zones, facts, indicators } = report
  const finished = scenario.status === 'finished'
  // Ett drag kan ha insikter utan att något annat har hänt.
  const playedTurns = turns.filter(
    ({ actions, cards, events, moves }) =>
      actions.length + cards.length + events.length + moves.length > 0, // agy
  )

  return (
    <ModeContext value={scenario.mode}>
      <main className="space-y-8">
        <SituationBar label="AAR" scenario={scenario}>
          <div className="flex flex-wrap items-center gap-4">
            <a
              href={`#/scenarios/${scenarioId}`}
              onClick={(event) => {
                if (
                  unsavedConclusions &&
                  !window.confirm('Du har osparade slutsatser. Vill du lämna efterhandsanalysen ändå?')
                ) {
                  event.preventDefault()
                }
              }}
              className="font-mono text-sm text-accent underline underline-offset-4"
            >
              Tillbaka till spelet
            </a>
            <BackupRun scenarioId={scenario.id} />
          </div>
        </SituationBar>

        {!finished && (
          <p className="panel px-5 py-4">
            <strong className="text-accent">Spelet pågår.</strong> Det här är läget hittills.
          </p>
        )}

        <section>
          <SectionTitle>Avslutningen</SectionTitle>
          {error && (
            <p role="alert" className="mb-4 text-red-400">
              {error}
            </p>
          )}
          <Closing
            report={report}
            onFinish={(status) => runAndReload(() => updateScenario(scenarioId, { status }))}
            onReveal={() => runAndReload(() => revealGoals(scenarioId))}
          />
        </section>

        <Feature name="reflections">
          <ReflectionReport
            reflections={report.reflections}
            actors={actors}
            onExclude={(id, excluded) => changeAndReload(() => excludeReflection(id, excluded))}
          />
        </Feature>

        <Feature name="insights">
          <InsightReport
            turns={turns}
            actors={actors}
            items={report.action_items}
            onAddItem={addItem}
          />
        </Feature>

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
                turnLabel={scenario.turn_labels?.[String(turn)]}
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

        {(tokens.length > 0 || (report.annotations?.length ?? 0) > 0) && (
          <section className="max-w-4xl">
            <SectionTitle>Kartans läge</SectionTitle>
            <Map
              tokens={tokens}
              annotations={report.annotations}
              actors={actors}
              zones={zones}
              mapTemplate={scenario.map_template}
              mapImageId={scenario.map_image_id}
              mapOverlay={scenario.map_overlay}
            />
          </section>
        )}

        <section>
          <SectionTitle>Slutsatser</SectionTitle>
          <ConclusionsForm
            label="Vad säger spelet om analysfrågan?"
            button="Spara slutsatser"
            placeholder="2–3 korta punkter"
            conclusions={scenario.conclusions}
            onDirtyChange={setUnsavedConclusions}
            onSave={(conclusions) => updateScenario(scenarioId, { conclusions })}
          >
            {(text, addLine) =>
              aiStatus?.lessons && (
                <LessonsPanel lessons={aiStatus.lessons} conclusions={text} onAdd={addLine} />
              )
            }
          </ConclusionsForm>
        </section>

        {/* AI-analysen bygger på de dolda målen, så den hör till tiden efter spelet. */}
        {finished && aiStatus && (!isAiOff(aiStatus) || aiStatus.analysis.length > 0) && (
          <section>
            <SectionTitle>AI-analys</SectionTitle>
            <AiContext value={{ status: aiStatus, refresh: refreshAi }}>
              <AnalysisPanel report={report} onAddItem={addItem} />
            </AiContext>
          </section>
        )}

        <Feature name="action_items">
          <section>
            <SectionTitle>Åtgärder</SectionTitle>
            <ActionItemList report={report} onChange={changeAndReload} />
          </section>
        </Feature>

        <section>
          <SectionTitle>Presentation</SectionTitle>
          <DeckPanel
            report={report}
            hasAnalysis={Boolean(aiStatus?.analysis.some(({ status }) => status === 'godkänd'))}
            hasUnsavedConclusions={unsavedConclusions}
          />
        </section>
      </main>
    </ModeContext>
  )
}

export default Report
