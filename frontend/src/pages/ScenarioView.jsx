import { useRef, useState } from 'react'
import { AiContext } from '../aiContext.js'
import {
  adjudicateAction,
  confirmToken,
  createAction,
  createActor,
  createCapability,
  createFact,
  createIndicator,
  createIndicatorChange,
  createInsight,
  deleteCounter,
  deleteFact,
  deleteIndicatorChange,
  deleteInsight,
  drawCard,
  getPackage,
  hideToken,
  lockAssessment,
  nextTurn,
  reopenAction,
  resetScenario,
  restoreCapability,
  restoreFact,
  returnCard,
  revealActions,
  revokeFact,
  switchToFullMode,
  unlockAssessment,
  updateAction,
  updateAi,
  updateScenario,
  updateToken,
} from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'
import ActorStage from '../components/ActorStage.jsx'
import AiPanel from '../components/AiPanel.jsx'
import Background from '../components/Background.jsx'
import EventDeck from '../components/EventDeck.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import GmMenu from '../components/GmMenu.jsx'
import HowToPlay from '../components/HowToPlay.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Button from '../components/Button.jsx'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import Improvise from '../components/Improvise.jsx'
import InsightButton from '../components/InsightButton.jsx'
import InsightCounter from '../components/InsightCounter.jsx'
import InvitePlayers from '../components/InvitePlayers.jsx'
import LevelSuggestions from '../components/LevelSuggestions.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import OwnMap from '../components/OwnMap.jsx'
import Question from '../components/Question.jsx'
import RevealActions from '../components/RevealActions.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationFacts from '../components/SituationFacts.jsx'
import StaleFacts from '../components/StaleFacts.jsx'
import TabBar from '../components/TabBar.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStatus from '../components/TurnStatus.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import { withLabels } from '../components/moveLabels.js'
import { countReady, isRevealed, missingActors, phaseOf } from '../components/turnPhase.js'
import { tabClass } from '../components/viewTabs.js'
import { ModeContext, modeName } from '../features.js'
import { useAiStatus, useGmScenario } from '../useGmScenario.js'

const MIN_ACTORS = 2
// På en smal skärm löses kolumnerna upp (contents) och en flik visas i taget.
const COLUMN = 'min-w-0 max-lg:contents lg:flex lg:flex-col lg:gap-8'

function ScenarioView({ scenarioId }) {
  const { scenario, error, setError, gone, runAndReload } = useGmScenario(scenarioId)
  const ai = useAiStatus(scenarioId, gone ? undefined : scenario?.revision)
  const [resets, setResets] = useState(0) // ingår i key, så att allt börjar om tomt
  const [doneShifts, setDoneShifts] = useState([]) // ändringar vars förslag är hanterade
  // Markören som väntar på ett klick på kartan: { tokenId, actionId } eller null.
  // actionId är handlingen som flytten hör till, om den valdes på ett handlingskort.
  const [selection, setSelection] = useState(null)
  const [pickedId, setPickedId] = useState(null) // aktören som visas, null = den första
  const [tab, setTab] = useState('draget') // fliken på en smal skärm
  const mapRef = useRef(null)

  if (gone) return <MissingRun />
  if (!scenario) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar scenario'}</p>
  }

  const turnActions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  const pastActions = scenario.actions.filter((action) => action.turn < scenario.current_turn)
  const turnOpen = turnActions.every((action) => action.success === null)
  const readyCount = countReady(scenario.actors, turnActions)
  const revealed = isRevealed(scenario)
  // En aktör som läggs till efter avslöjandet måste också lägga sin handling.
  const canAdjudicate =
    revealed &&
    missingActors(scenario.actors, turnActions, scenario.skipped_actor_ids).length === 0

  const turnCards = scenario.cards.filter((card) => card.drawn_turn === scenario.current_turn)
  const turnEvents = scenario.events.filter((event) => event.turn === scenario.current_turn)
  const hasCards = scenario.cards.length > 0 || scenario.cards_left > 0
  const hasMap = scenario.has_map
  const hasOwnMap = !hasMap && scenario.zones.length > 0
  const phase = phaseOf(scenario)

  const moves = withLabels(scenario.moves, scenario.tokens)
  // Samma regel som i backend: fri uppställning först, därefter bara efter ett avgörande.
  let moveRule = 'locked'
  if (scenario.actions.length === 0) moveRule = 'setup'
  else if (!turnOpen) moveRule = 'open'

  function handleMoveToken(id, position) {
    const actionId = selection?.tokenId === id ? selection.actionId : null
    return runAndReload(() => updateToken(id, { ...position, action_id: actionId }))
  }

  // Flytta markör på ett handlingskort: visa kartan, som kan ligga på en annan flik.
  function handleSelect(next) {
    setSelection(next)
    if (!next) return
    setTab('karta')
    requestAnimationFrame(() => mapRef.current?.scrollIntoView({ block: 'nearest' }))
  }

  // Valet av markör gäller inte längre när draget låses eller byts.
  function runAndDeselect(change) {
    setSelection(null)
    return runAndReload(change)
  }

  // Aktören sparas först, sedan korten ett i taget.
  async function handleAddActor(actor, capabilities) {
    let cardError = null
    const added = await runAndReload(async () => {
      const { id } = await createActor(scenarioId, actor)
      try {
        for (const capability of capabilities) await createCapability(scenarioId, id, capability)
      } catch (err) {
        cardError = err.message
      }
    })
    if (cardError) setError(`Aktören är sparad, men inte alla förmågekort: ${cardError}`)
    return added
  }

  // Ett eget fönster att dra till projektorn. Ett nytt klick visar samma fönster igen.
  function openProjector() {
    window
      .open(
        `#/scenarios/${scenarioId}/projektor`,
        `projektor-${scenarioId}`,
        'popup,width=1280,height=720',
      )
      ?.focus()
  }

  async function handleReset() {
    setSelection(null)
    if (await runAndReload(() => resetScenario(scenarioId))) {
      setPickedId(null)
      setResets(resets + 1)
      setDoneShifts([])
    }
  }

  const handleAddInsight = (insight) => runAndReload(() => createInsight(scenarioId, insight))

  const handleAddFact = (fact) => runAndReload(() => createFact(scenarioId, fact))
  const handleRevokeFact = (id, actionId) => runAndReload(() => revokeFact(id, actionId))

  const handleChangeIndicator = (id, change) =>
    runAndReload(() => createIndicatorChange(id, change))
  const handleDeleteIndicatorChange = (id) => runAndReload(() => deleteIndicatorChange(id))

  const suggestionsFor = (actionId) => (
    <LevelSuggestions
      scenario={scenario}
      actionId={actionId}
      doneIds={doneShifts}
      onDone={(id) => setDoneShifts([...doneShifts, id])}
      onAddFact={handleAddFact}
      onRevokeFact={handleRevokeFact}
    />
  )

  const usedFactIds = scenario.actions.flatMap((action) => action.supporting_fact_ids)

  function actorNameOf(actionId) {
    const action = scenario.actions.find((item) => item.id === actionId)
    return scenario.actors.find((actor) => actor.id === action.actor_id).name
  }

  const handleUpdateAction = (id, changes) => runAndReload(() => updateAction(id, changes))

  const actionsOf = (actor) => turnActions.filter((action) => action.actor_id === actor.id)

  // Det som går att göra med ett handlingskort i det aktuella draget, se ActionCard.
  const tools = {
    onUpdate: handleUpdateAction,
    onAdjudicate: (id, strong) => runAndReload(() => adjudicateAction(id, strong)),
    onLock: (id, strong) => runAndReload(() => lockAssessment(id, strong)),
    onUnlock: (id) => runAndReload(() => unlockAssessment(id)),
    onReopen: (id, reason) => runAndDeselect(() => reopenAction(id, reason)),
    onAddInsight: handleAddInsight,
    onAddFact: handleAddFact,
    onRevokeFact: handleRevokeFact,
    onChangeIndicator: handleChangeIndicator,
    onDeleteIndicatorChange: handleDeleteIndicatorChange,
    onDeleteCounter: (id) => runAndReload(() => deleteCounter(id)),
    suggestionsFor,
  }

  const on = (id) => tabClass(tab, id)
  const tabs = [
    {
      id: 'draget',
      label: 'Draget',
      content: turnActions.map(({ id, counter_count: count }) => `${id}-${count}`).join(),
    },
    (hasMap || hasOwnMap) && { id: 'karta', label: 'Karta' },
    { id: 'laget', label: 'Läget' },
    { id: 'mer', label: 'Mer' },
  ].filter(Boolean)

  const helpFirst = scenario.actions.length === 0
  const help = (
    <HowToPlay key={`help-${resets}`} startOpen={helpFirst} mode={scenario.mode} />
  )

  return (
    <AiContext value={ai}>
      <ModeContext value={scenario.mode}>
        <main className="flex flex-col gap-8 max-lg:gap-6 max-lg:pb-24">
          {helpFirst && <div className={on('mer')}>{help}</div>}

          <SituationBar
            label={`DRAG ${scenario.current_turn}`}
            scenario={{ title: scenario.title }} // frågan och bakgrunden visas för sig
          >
            {/* relative: rutorna till knapparna placeras under raden */}
            <div className="relative flex flex-wrap items-center gap-3 max-lg:basis-full">
              <p className="font-mono text-sm text-muted">{modeName(scenario.mode)}</p>
              <div className="max-md:hidden">
                <Button secondary type="button" onClick={openProjector}>
                  Öppna projektorvy
                </Button>
              </div>
              <Feature name="insights">
                <InsightButton onAdd={handleAddInsight} />
                <InsightCounter
                  insights={scenario.insights.filter(
                    (insight) => insight.turn === scenario.current_turn,
                  )}
                  actorNameOf={actorNameOf}
                  onDelete={(id) => runAndReload(() => deleteInsight(id))}
                />
              </Feature>
              <GmMenu
                scenario={scenario}
                onSwitchMode={(reason) => runAndReload(() => switchToFullMode(scenarioId, reason))}
                loadPackage={() => getPackage(scenarioId)}
                onReset={handleReset}
              />
            </div>
          </SituationBar>

          {/* contents: stegraden följer med när sidan rullas */}
          <div className="contents">
            <Feature name="turn_steps">
              <div className="-mb-8 max-lg:hidden">
                <SectionTitle>Steg i draget</SectionTitle>
              </div>
            </Feature>
            <TurnStepper phase={phase} />
          </div>

          {error && (
            <p role="alert" className="border border-red-400 bg-panel p-3 text-red-400">
              {error}
            </p>
          )}

          {/* Draget till vänster och det man slår upp till höger. */}
          <div className="flex flex-col gap-6 lg:grid lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:items-start lg:gap-8">
            <div className={COLUMN}>
              <section className={`@container ${on('draget')}`}>
                <SectionTitle>Aktörer</SectionTitle>
                {scenario.actors.length === 0 && (
                  <p className="text-muted">Inga aktörer än. Det behövs minst två.</p>
                )}
                {scenario.actors.length >= MIN_ACTORS && !revealed && (
                  <RevealActions
                    key={`${scenario.current_turn}-${resets}`}
                    count={readyCount}
                    total={scenario.actors.length}
                    onReveal={async () => {
                      if (await runAndDeselect(() => revealActions(scenarioId))) setPickedId(null)
                    }}
                  />
                )}
                {scenario.actors.length > 0 && (
                  <ActorStage
                    actors={scenario.actors}
                    actionsOf={actionsOf}
                    revealed={revealed}
                    pickedId={pickedId}
                    onPick={setPickedId}
                  >
                    {(actor) => (
                      <ActorColumn
                        key={`${scenario.current_turn}-${resets}`} // nytt drag ger tomma formulär
                        actor={actor}
                        actions={actionsOf(actor)}
                        cards={turnCards}
                        tokens={scenario.tokens}
                        zones={scenario.zones}
                        moves={moves}
                        facts={scenario.facts}
                        indicators={scenario.indicators}
                        selection={selection}
                        onSelect={handleSelect}
                        canAdjudicate={canAdjudicate}
                        tools={tools}
                        onCreateAction={(action) =>
                          runAndDeselect(() => createAction(scenarioId, action))
                        }
                        onRestoreCapability={(id, reason) =>
                          runAndReload(() => restoreCapability(id, reason))
                        }
                      />
                    )}
                  </ActorStage>
                )}
              </section>

              <div className={on('draget')}>
                <TurnStatus
                  phase={phase}
                  actors={scenario.actors}
                  turnActions={turnActions}
                  skippedIds={scenario.skipped_actor_ids}
                  onNextTurn={async () => {
                    if (await runAndDeselect(() => nextTurn(scenarioId))) setPickedId(null)
                  }}
                />
              </div>

              {/* Aktörerna är låsta när spelet har startat. Äldre scenarier kan ha för få. */}
              {scenario.actors.length < MIN_ACTORS && turnOpen && (
                <div className={on('draget')}>
                  <ActorForm
                    usedColors={scenario.actors.map((actor) => actor.color)}
                    onAdd={handleAddActor}
                  />
                </div>
              )}

              <div className={`space-y-4 max-lg:order-1 ${on('mer')}`}>
                <InvitePlayers scenarioId={scenarioId} actorCount={scenario.actors.length} />

                <details className="panel px-6 py-4">
                  <summary className="cursor-pointer font-mono text-lg font-bold text-accent">
                    Spelledarens anteckningar
                  </summary>
                  <div className="mt-4">
                    <ConclusionsForm
                      label="Visas aldrig i projektorvyn eller i efterhandsanalysen"
                      button="Spara anteckningar"
                      conclusions={scenario.gm_notes}
                      onSave={(notes) => updateScenario(scenarioId, { gm_notes: notes })}
                    />
                  </div>
                </details>

                <AiPanel
                  onUpdate={(changes) => runAndReload(() => updateAi(scenarioId, changes))}
                />
                {!helpFirst && help}
              </div>

              <div className={`max-lg:order-2 ${on('mer')}`}>
                <Timeline
                  actors={scenario.actors}
                  actions={pastActions}
                  cards={scenario.cards}
                  events={scenario.events.filter((event) => event.turn < scenario.current_turn)}
                  moves={moves}
                  facts={scenario.facts}
                  indicators={scenario.indicators}
                  onUpdateAction={handleUpdateAction}
                  onAddInsight={handleAddInsight}
                />
              </div>
            </div>

            <div className={COLUMN}>
              {/* Korten först tills den första handlingen finns, för då är det dags att dra. */}
              {hasCards && (
                <div className={`${turnActions.length === 0 ? '-order-1' : ''} ${on('laget')}`}>
                  <EventDeck
                    key={resets}
                    cards={turnCards}
                    actors={scenario.actors}
                    turnOpen={turnOpen}
                    cardsLeft={scenario.cards_left}
                    onDraw={() => runAndReload(() => drawCard(scenarioId))}
                    onReturn={(cardId) => runAndReload(() => returnCard(cardId))}
                  />
                </div>
              )}

              {hasMap && (
                <section ref={mapRef} className={`lg:-order-1 ${on('karta')}`}>
                  <SectionTitle>Karta</SectionTitle>
                  <Map
                    key={resets}
                    tokens={scenario.tokens}
                    zones={scenario.zones}
                    mapTemplate={scenario.map_template}
                    zoneHelp
                    moveRule={moveRule}
                    selection={selection}
                    onSelect={setSelection}
                    actors={scenario.actors}
                    onMoveToken={handleMoveToken}
                    onConfirmToken={(id, confirmed) =>
                      runAndReload(() => (confirmed ? confirmToken(id) : hideToken(id)))
                    }
                  />
                </section>
              )}

              {hasOwnMap && (
                <div className={on('karta')}>
                  <OwnMap zones={scenario.zones} />
                </div>
              )}

              <Feature name="indicators">
                <div className={`empty:hidden ${on('laget')}`}>
                  <IndicatorMeters
                    key={`indicators-${resets}`}
                    indicators={scenario.indicators}
                    turn={scenario.current_turn}
                    canAdd
                    suggestions={
                      <>
                        {suggestionsFor(null)}
                        <StaleFacts
                          scenario={scenario}
                          usedIds={usedFactIds}
                          onRevoke={handleRevokeFact}
                          onDelete={(id) => runAndReload(() => deleteFact(id))}
                        />
                      </>
                    }
                    onAdd={(indicator) => runAndReload(() => createIndicator(scenarioId, indicator))}
                    onChange={handleChangeIndicator}
                    onDelete={handleDeleteIndicatorChange}
                  />
                </div>
              </Feature>

              <Feature name="facts">
                <div className={on('laget')}>
                  <SituationFacts
                    key={`facts-${resets}`}
                    facts={scenario.facts.filter((fact) => fact.revoked_turn === null)}
                    indicators={scenario.indicators}
                    revoked={scenario.facts.filter((fact) => fact.revoked_turn !== null)}
                    turn={scenario.current_turn}
                    usedIds={usedFactIds}
                    onAdd={handleAddFact}
                    onRevoke={handleRevokeFact}
                    onRestore={(id) => runAndReload(() => restoreFact(id))}
                    onDelete={(id) => runAndReload(() => deleteFact(id))}
                  />
                </div>
              </Feature>

              <div className={`space-y-4 ${on('mer')}`}>
                <GmEvents events={turnEvents} />
                <Improvise
                  key={`improvise-${resets}`}
                  scenario={scenario}
                  turnOpen={turnOpen}
                  onSave={runAndReload}
                />
              </div>

              {scenario.question && (
                <div className={on('laget')}>
                  <Question text={scenario.question}>
                    {scenario.background && <Background text={scenario.background} />}
                  </Question>
                </div>
              )}
              {!scenario.question && scenario.background && (
                <div className={`panel px-6 py-4 ${on('laget')}`}>
                  <Background text={scenario.background} />
                </div>
              )}
            </div>
          </div>

          <TabBar tabs={tabs} active={tab} onChange={setTab} />
        </main>
      </ModeContext>
    </AiContext>
  )
}

export default ScenarioView
