import { useCallback, useEffect, useState } from 'react'
import {
  changeScribeIndicator,
  clearScribeAnnotations,
  confirmScribeToken,
  createOwnAction,
  createScribeActionItem,
  createScribeAnnotation,
  createScribeFact,
  createScribeInsight,
  createScribeNote,
  deleteOwnCounter,
  deleteScribeActionItem,
  deleteScribeAnnotation,
  deleteScribeFact,
  deleteScribeIndicatorChange,
  deleteScribeInsight,
  deleteScribeNote,
  getScribeReport,
  getScribeScenario,
  hideScribeToken,
  moveScribeToken,
  restoreScribeFact,
  revokeScribeFact,
  saveScribeConclusions,
  updateOwnAction,
  updateScribeActionItem,
  updateScribeInsight,
  updateScribeNote,
} from '../api.js'
import ActionItemList from '../components/ActionItemList.jsx'
import ActorColumn from '../components/ActorColumn.jsx'
import Button from '../components/Button.jsx'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import DecisionTimer from '../components/DecisionTimer.jsx'
import EventCard from '../components/EventCard.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import InputModeToggle from '../components/InputModeToggle.jsx'
import InsightButton from '../components/InsightButton.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import NoteForm from '../components/NoteForm.jsx'
import NoteList from '../components/NoteList.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationFacts from '../components/SituationFacts.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import { INSIGHT_KINDS } from '../components/insightKinds.js'
import { useInputMode } from '../components/inputMode.js'
import { withLabels } from '../components/moveLabels.js'
import { isRevealed, phaseOf } from '../components/turnPhase.js'
import { ModeContext } from '../features.js'
import { usePolledScenario } from '../usePolledScenario.js'

const SCRIBE_ITEM_API = {
  create: createScribeActionItem,
  update: updateScribeActionItem,
  remove: deleteScribeActionItem,
}

const VIEWS = [
  ['draget', 'Draget & karta'],
  ['laget', 'Fakta, mätare & logg'],
  ['avslutning', 'Slutsatser & åtgärder'],
]

// Sekreterarens (servant) arbetsyta för en omgång.
// Kan skriva in handlingar, motargument, berättelser, fakta, indikatorer, insikter, anteckningar,
// slutsatser, åtgärder samt flytta och rita på kartan. Kan aldrig byta steg, avslöja eller avgöra.
function ScribeGame({ scenarioId }) {
  const { scenario, error: pollError, gone, refresh } = usePolledScenario(
    scenarioId,
    getScribeScenario,
  )
  const [view, setView] = useState('draget')
  const [activeActorId, setActiveActorId] = useState(null)
  const [selection, setSelection] = useState(null)
  const [drawing, setDrawing] = useState(false)
  const [bigMap, setBigMap] = useState(false)
  const [actionError, setActionError] = useState(null)
  const [report, setReport] = useState(null)
  const [inputMode, setInputMode] = useInputMode(scenarioId)
  const waitForPlayers = inputMode === 'own'

  const revision = scenario?.revision
  const loadReport = useCallback(async () => {
    try {
      setReport(await getScribeReport(scenarioId))
    } catch {
      // Behåll senaste rapporten vid tillfälligt avbrott.
    }
  }, [scenarioId])

  useEffect(() => {
    if (revision === undefined || view !== 'avslutning') return undefined
    let active = true
    getScribeReport(scenarioId).then(
      (next) => active && setReport(next),
      () => {},
    )
    return () => {
      active = false
    }
  }, [scenarioId, revision, view])

  async function run(work) {
    setActionError(null)
    try {
      await work()
      await refresh()
      return true
    } catch (err) {
      setActionError(err.message)
      return false
    }
  }

  if (gone) return <MissingRun />
  if (!scenario) {
    return (
      <p className={pollError ? 'text-red-400' : 'text-muted'}>
        {pollError?.message ?? 'Hämtar läget'}
      </p>
    )
  }

  const turn = scenario.current_turn
  const finished = scenario.status === 'finished'
  const revealed = isRevealed(scenario)
  const turnActions = scenario.actions.filter((action) => action.turn === turn)
  const turnCards = scenario.cards.filter((card) => card.drawn_turn === turn)
  const turnEvents = scenario.events.filter((event) => event.turn === turn)
  const turnMoves = withLabels(
    scenario.moves.filter((move) => move.turn === turn),
    scenario.tokens,
  )
  const hasAnyAction = scenario.actions.length > 0
  const hasDecidedInTurn = turnActions.some((action) => action.success !== null)
  const moveRule = !hasAnyAction ? 'setup' : hasDecidedInTurn ? 'open' : 'locked'
  const neutralOpen = !hasDecidedInTurn && turnActions.length === 0

  const currentActor =
    scenario.actors.find((actor) => actor.id === activeActorId) ?? scenario.actors[0] ?? null

  const activeFacts = scenario.facts.filter((fact) => fact.revoked_turn === null)
  const revokedFacts = scenario.facts.filter((fact) => fact.revoked_turn !== null)
  const usedFactIds = [...new Set(scenario.actions.flatMap((action) => action.supporting_fact_ids))]

  // ActionCard-verktyg utan avgörande, återöppnande och AI (de tillhör spelledaren/master).
  const cardTools = {
    onUpdate: (actionId, changes) => run(() => updateOwnAction(actionId, changes)),
    onAddInsight: (insight) => run(() => createScribeInsight(scenarioId, insight)),
    onAddFact: (fact) => run(() => createScribeFact(scenarioId, fact)),
    onRevokeFact: (factId, actionId) => run(() => revokeScribeFact(factId, actionId)),
    onChangeIndicator: (indicatorId, change) =>
      run(() => changeScribeIndicator(indicatorId, change)),
    onDeleteIndicatorChange: (changeId) => run(() => deleteScribeIndicatorChange(changeId)),
    onDeleteCounter: (counterId) => run(() => deleteOwnCounter(counterId)),
  }

  return (
    <ModeContext value={scenario.mode}>
      <main className="mx-auto max-w-7xl space-y-6 pb-16 text-ink">
        <SituationBar
          label={`SEKRETERARE · DRAG ${turn}`}
          turnLabel={scenario.turn_labels?.[String(turn)]}
          scenario={scenario}
          foldBackground
        >
          <div className="flex flex-wrap items-center gap-3">
            {!finished && <DecisionTimer scenario={scenario} />}
            <p className="text-sm text-muted">
              Spelledaren styr steg, avslöjande och tärning. Här sköter du text, karta och logg.
            </p>
          </div>
        </SituationBar>

        {finished ? (
          <p className="panel border-accent px-5 py-4 text-sm">
            <strong className="font-mono text-accent">Omgången är avslutad.</strong> Använd fliken{' '}
            <strong>Slutsatser &amp; åtgärder</strong> för att dokumentera efterhandsanalysen.
          </p>
        ) : (
          <TurnStepper phase={phaseOf(scenario)} />
        )}

        <nav aria-label="Sekreterarens delar" className="flex flex-wrap gap-2 border-b border-line pb-3">
          {VIEWS.map(([id, label]) => (
            <Button
              key={id}
              type="button"
              secondary={view !== id}
              onClick={() => setView(id)}
            >
              {label}
            </Button>
          ))}
        </nav>

        {(actionError || pollError) && (
          <p role="alert" className="border border-red-400/70 bg-red-500/10 px-4 py-2 text-sm text-red-300">
            {actionError ?? 'Ingen kontakt med servern. Visar det senaste läget.'}
          </p>
        )}

        <div hidden={view !== 'draget'} className="space-y-6">
          {(turnCards.length > 0 || turnEvents.length > 0) && (
            <div className="space-y-3">
              <GmEvents events={turnEvents} />
              {turnCards.map((card) => (
                <EventCard key={card.id} card={card} actors={scenario.actors} />
              ))}
            </div>
          )}

          <div
            className={`grid items-start gap-6 ${
              !scenario.has_map
                ? ''
                : bigMap
                  ? 'lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]'
                  : 'lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]'
            }`}
          >
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-2" role="tablist" aria-label="Aktörer">
                  {scenario.actors.map((actor) => {
                    const count = turnActions.filter((action) => action.actor_id === actor.id).length
                    const missingNarrative = turnActions.some(
                      (action) =>
                        action.actor_id === actor.id && action.success !== null && !action.narrative,
                    )
                    const selected = currentActor?.id === actor.id
                    return (
                      <button
                        key={actor.id}
                        type="button"
                        role="tab"
                        aria-selected={selected}
                        onClick={() => setActiveActorId(actor.id)}
                        className={`border-l-4 px-3 py-2 text-left font-mono text-sm ${
                          selected
                            ? 'bg-panel font-bold text-ink ring-1 ring-accent'
                            : 'bg-night/70 text-muted hover:text-ink'
                        }`}
                        style={{ borderColor: actor.color }}
                      >
                        {actor.name}
                        <span className="ml-2 text-xs text-accent">
                          {missingNarrative ? 'berättelse saknas' : count > 0 ? `${count}` : 'väntar'}
                        </span>
                      </button>
                    )
                  })}
                </div>
                {!finished && <InputModeToggle value={inputMode} onChange={setInputMode} />}
              </div>

              {scenario.actors.map((actor) => (
                <div key={actor.id} hidden={actor.id !== currentActor?.id}>
                  <ActorColumn
                    actor={actor}
                    actors={scenario.actors}
                    actions={turnActions.filter((action) => action.actor_id === actor.id)}
                    turnActions={turnActions}
                    cards={turnCards}
                    tokens={scenario.tokens}
                    zones={scenario.zones}
                    moves={turnMoves}
                    facts={scenario.facts}
                    selection={selection}
                    onSelect={setSelection}
                    canAdjudicate={revealed}
                    waitForPlayer={waitForPlayers && !actor.gm_controlled}
                    indicators={scenario.indicators}
                    tools={cardTools}
                    onCreateAction={(action) => run(() => createOwnAction(scenarioId, action))}
                  />
                </div>
              ))}
            </div>

            {scenario.has_map && (
              <section className="space-y-3">
                <div className="flex items-center justify-between gap-3">
                  <h2 className="font-mono font-bold">Karta</h2>
                  <div className="flex items-center gap-2">
                    {!drawing && (
                      <Button
                        secondary
                        type="button"
                        onClick={() => {
                          setDrawing(true)
                          setSelection(null)
                          setBigMap(true)
                        }}
                      >
                        Rita
                      </Button>
                    )}
                    <div className="max-lg:hidden">
                      <Button secondary type="button" onClick={() => setBigMap(!bigMap)}>
                        {bigMap ? 'Förminska' : 'Förstora'}
                      </Button>
                    </div>
                  </div>
                </div>
                <Map
                  tokens={scenario.tokens}
                  annotations={scenario.annotations}
                  actors={scenario.actors}
                  zones={scenario.zones}
                  mapTemplate={scenario.map_template}
                  mapImageId={scenario.map_image_id}
                  mapOverlay={scenario.map_overlay}
                  moveRule={moveRule}
                  neutralOpen={neutralOpen}
                  selection={selection}
                  onSelect={setSelection}
                  onMoveToken={(tokenId, position) => {
                    // Flytten från ett handlingskort hör till den handlingen i loggen.
                    const actionId = selection?.tokenId === tokenId ? selection.actionId : null
                    return run(async () => {
                      await moveScribeToken(tokenId, { ...position, action_id: actionId })
                      setSelection(null)
                    })
                  }}
                  onConfirmToken={(tokenId, confirmed) =>
                    run(() => (confirmed ? confirmScribeToken(tokenId) : hideScribeToken(tokenId)))
                  }
                  drawing={drawing}
                  onDrawingChange={setDrawing}
                  onCreateAnnotation={(annotation) =>
                    run(() => createScribeAnnotation(scenarioId, annotation))
                  }
                  onDeleteAnnotation={(annotationId) =>
                    run(() => deleteScribeAnnotation(annotationId))
                  }
                  onClearAnnotations={() => run(() => clearScribeAnnotations(scenarioId))}
                  zoneHelp
                />
              </section>
            )}
          </div>
        </div>

        <div hidden={view !== 'laget'} className="space-y-8">
          <Feature name="facts">
            <SituationFacts
              facts={activeFacts}
              revoked={revokedFacts}
              indicators={scenario.indicators}
              turn={turn}
              usedIds={usedFactIds}
              onAdd={(fact) => run(() => createScribeFact(scenarioId, fact))}
              onRevoke={(factId, actionId) => run(() => revokeScribeFact(factId, actionId))}
              onRestore={(factId) => run(() => restoreScribeFact(factId))}
              onDelete={(factId) => run(() => deleteScribeFact(factId))}
            />
          </Feature>

          <Feature name="indicators">
            <IndicatorMeters
              indicators={scenario.indicators}
              turn={turn}
              canAdd={false}
              onChange={(indicatorId, change) =>
                run(() => changeScribeIndicator(indicatorId, change))
              }
              onDelete={(changeId) => run(() => deleteScribeIndicatorChange(changeId))}
            />
          </Feature>

          <Feature name="insights">
            <section className="space-y-4">
              <SectionTitle>Insikter</SectionTitle>
              <div className="panel space-y-4 p-5">
                <div className="relative">
                  <InsightButton
                    onAdd={(insight) => run(() => createScribeInsight(scenarioId, insight))}
                  />
                </div>
                <NoteList
                  label="Insikter"
                  notes={scenario.insights}
                  empty="Inga insikter än."
                  headingOf={(note) =>
                    `Drag ${note.turn} · ${INSIGHT_KINDS[note.kind] ?? note.kind}`
                  }
                  onSave={(id, fields) => run(() => updateScribeInsight(id, fields))}
                  onDelete={(id) => run(() => deleteScribeInsight(id))}
                />
              </div>
            </section>
          </Feature>

          <section className="space-y-4">
            <SectionTitle>Delade anteckningar</SectionTitle>
            <div className="panel space-y-5 p-5">
              <p className="text-sm text-muted">
                Syns bara för spelledaren och sekreteraren – aldrig på projektorn eller i
                rapporten.
              </p>
              <NoteForm onAdd={(text) => run(() => createScribeNote(scenarioId, text))} />
              <NoteList
                label="Anteckningar"
                notes={scenario.notes}
                empty="Inga anteckningar än."
                headingOf={(note) => (note.turn ? `Drag ${note.turn}` : 'Tidigare')}
                onSave={(id, text) => run(() => updateScribeNote(id, text))}
                onDelete={(id) => run(() => deleteScribeNote(id))}
              />
            </div>
          </section>
        </div>

        <div hidden={view !== 'avslutning'} className="space-y-8">
          <section className="space-y-4">
            <SectionTitle>Slutsatser</SectionTitle>
            <div className="panel p-5">
              <ConclusionsForm
                label="Vad säger spelet om analysfrågan?"
                button="Spara slutsatser"
                placeholder="2–3 korta punkter"
                conclusions={scenario.conclusions}
                onSave={async (conclusions) => {
                  await saveScribeConclusions(scenarioId, conclusions)
                  await refresh()
                }}
              />
            </div>
          </section>

          <Feature name="action_items">
            <section className="space-y-4">
              <SectionTitle>Åtgärder</SectionTitle>
              {report ? (
                <ActionItemList
                  report={report}
                  api={SCRIBE_ITEM_API}
                  canDownload={false}
                  onChange={async (change) => {
                    await change()
                    await Promise.all([refresh(), loadReport()])
                  }}
                />
              ) : (
                <p className="text-muted">Hämtar åtgärdslistan</p>
              )}
            </section>
          </Feature>
        </div>
      </main>
    </ModeContext>
  )
}

export default ScribeGame
