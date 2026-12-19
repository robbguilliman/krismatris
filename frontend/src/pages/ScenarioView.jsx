import { useCallback, useEffect, useState } from 'react'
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
  getAiStatus,
  getRevision,
  getPackage,
  getScenario,
  hideToken,
  nextTurn,
  refreshScenario,
  reopenAction,
  resetScenario,
  restoreCapability,
  restoreFact,
  returnCard,
  revealActions,
  revokeFact,
  switchToFullMode,
  updateAction,
  updateAi,
  updateScenario,
  updateToken,
} from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'
import AiPanel from '../components/AiPanel.jsx'
import Background from '../components/Background.jsx'
import EventDeck from '../components/EventDeck.jsx'
import ExportScenario from '../components/ExportScenario.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import HowToPlay from '../components/HowToPlay.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Button from '../components/Button.jsx'
import ConclusionsForm from '../components/ConclusionsForm.jsx'
import ConfirmButton from '../components/ConfirmButton.jsx'
import IndicatorSuggestion from '../components/IndicatorSuggestion.jsx'
import Improvise from '../components/Improvise.jsx'
import InsightButton from '../components/InsightButton.jsx'
import InsightCounter from '../components/InsightCounter.jsx'
import InvitePlayers from '../components/InvitePlayers.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import OwnMap from '../components/OwnMap.jsx'
import Question from '../components/Question.jsx'
import ResetScenario from '../components/ResetScenario.jsx'
import RevealActions from '../components/RevealActions.jsx'
import SituationBar from '../components/SituationBar.jsx'
import SituationFacts from '../components/SituationFacts.jsx'
import SwitchMode from '../components/SwitchMode.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStatus from '../components/TurnStatus.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import { contradicts, isClear, levelShift, suggestedFact } from '../components/indicatorLevel.js'
import { withLabels } from '../components/moveLabels.js'
import { countReady, isRevealed, missingActors, phaseOf } from '../components/turnPhase.js'
import { ModeContext, canSwitchToFull, modeName } from '../features.js'
import { POLL_TIME } from '../usePolledScenario.js'

const MIN_ACTORS = 2

function ScenarioView({ scenarioId }) {
  const [scenario, setScenario] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)
  const [gone, setGone] = useState(false) // sant när omgången är borttagen
  const [resets, setResets] = useState(0) // ingår i key, så att allt börjar om tomt
  const [doneShifts, setDoneShifts] = useState([]) // ändringar vars förslag är hanterade
  // Markören som väntar på ett klick på kartan: { tokenId, actionId } eller null.
  // actionId är handlingen som flytten hör till, om den valdes på ett handlingskort.
  const [selection, setSelection] = useState(null)
  const [aiStatus, setAiStatus] = useState(null) // modellen och kostnaden, se aiContext.js
  const [aiCalls, setAiCalls] = useState(0) // ökar efter varje fråga till AI:n
  const refreshAi = useCallback(() => setAiCalls((count) => count + 1), [])

  useEffect(() => {
    getScenario(scenarioId)
      .then(setScenario)
      .catch((err) => (err.status === 404 ? setGone(true) : setError(err.message)))
  }, [scenarioId])

  // Spelarna skriver på sina egna datorer, så vyn frågar efter ändringar var tredje sekund.
  // Det du håller på att skriva finns kvar, för formulären sparar sin text själva.
  const shownRevision = scenario?.revision
  useEffect(() => {
    if (shownRevision === undefined || gone) return
    let stopped = false // true när ett nyare läge visas eller sidan stängs
    const timer = setInterval(async () => {
      try {
        const { revision } = await getRevision(scenarioId)
        if (stopped || revision === shownRevision) return
        const next = await refreshScenario(scenarioId)
        if (!stopped) setScenario(next)
      } catch (err) {
        if (!stopped && err.status === 404) setGone(true) // då slutar frågorna
        // Annars kommer nästa försök om tre sekunder. Egna ändringar visar sina fel själva.
      }
    }, POLL_TIME)
    return () => {
      stopped = true
      clearInterval(timer)
    }
  }, [scenarioId, shownRevision, gone])

  useEffect(() => {
    if (shownRevision === undefined || gone) return
    let stopped = false
    getAiStatus(scenarioId)
      .then((status) => !stopped && setAiStatus(status))
      .catch(() => {}) // priset saknas då, men spelet fungerar
    return () => {
      stopped = true
    }
  }, [scenarioId, shownRevision, aiCalls, gone])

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

  // Förslag på fakta när en indikator har bytt nivå i draget. De visas där ändringen gjordes:
  // på handlingskortet, eller under Indikatorer när actionId är null.
  function suggestionsFor(actionId) {
    const validFacts = scenario.facts.filter((fact) => fact.revoked_turn === null)
    const olderFacts = validFacts.filter((fact) => fact.created_turn < scenario.current_turn)
    const isNeeded = (shift) =>
      (isClear(shift.now) && !validFacts.some((fact) => fact.text === suggestedFact(shift))) ||
      (isClear(shift.before) && olderFacts.length > 0)
    // Bara en lyckad handling får stå som källa till ett faktum, annars blir det spelledaren.
    const action = scenario.actions.find((item) => item.id === actionId)
    const sourceId = action?.success ? actionId : null

    return scenario.indicators
      .map((indicator) => levelShift(indicator, scenario.current_turn))
      .filter(
        (shift) =>
          shift &&
          shift.change.action_id === actionId &&
          !doneShifts.includes(shift.change.id) &&
          isNeeded(shift),
      )
      .map((shift) => (
        <IndicatorSuggestion
          key={shift.change.id}
          shift={shift}
          facts={olderFacts}
          onAdd={(text) => handleAddFact({ text, source_action_id: sourceId })}
          onRevoke={(id) => handleRevokeFact(id, sourceId)}
          onDone={() => setDoneShifts([...doneShifts, shift.change.id])}
        />
      ))
  }

  const usedFactIds = scenario.actions.flatMap((action) => action.supporting_fact_ids)

  // Fakta från draget som inte stämmer med mätaren, oftast för att en ändring har ångrats.
  // Äldre fakta tar förslagen hand om.
  function staleFacts() {
    return scenario.facts
      .filter(
        (fact) =>
          fact.revoked_turn === null &&
          fact.created_turn === scenario.current_turn &&
          scenario.indicators.some((indicator) => contradicts(fact, indicator)),
      )
      .map((fact) => (
        <p key={`stale-${fact.id}`} className="border border-accent bg-panel p-3">
          Faktumet <strong>{fact.text}</strong> stämmer inte längre med mätaren.{' '}
          {usedFactIds.includes(fact.id) ? (
            <ConfirmButton
              label="Upphäv"
              confirmLabel="Ja, upphäv"
              onConfirm={() => handleRevokeFact(fact.id, null)}
            />
          ) : (
            <ConfirmButton
              label="Ta bort"
              confirmLabel="Ja, ta bort"
              onConfirm={() => runAndReload(() => deleteFact(fact.id))}
            />
          )}
        </p>
      ))
  }

  function actorNameOf(actionId) {
    const action = scenario.actions.find((item) => item.id === actionId)
    return scenario.actors.find((actor) => actor.id === action.actor_id).name
  }

  const handleUpdateAction = (id, changes) => runAndReload(() => updateAction(id, changes))

  return (
    <AiContext value={{ status: aiStatus, refresh: refreshAi }}>
      <ModeContext value={scenario.mode}>
        <main className="space-y-8">
          <HowToPlay
            key={`help-${resets}`}
            startOpen={scenario.actions.length === 0}
            mode={scenario.mode}
          />

          <SituationBar
            label={`DRAG ${scenario.current_turn}`}
            scenario={{ title: scenario.title }} // frågan och bakgrunden visas för sig
          >
            {/* relative: insikternas rutor placeras under raden */}
            <div className="relative flex flex-wrap items-center gap-4">
              <p className="font-mono text-sm text-muted">{modeName(scenario.mode)}</p>
              {canSwitchToFull(scenario) && (
                <SwitchMode
                  onSwitch={(reason) => runAndReload(() => switchToFullMode(scenarioId, reason))}
                />
              )}
              <Button secondary type="button" onClick={openProjector}>
                Öppna projektorvy
              </Button>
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
              <a
                href={`#/scenarios/${scenarioId}/report`}
                className="font-mono text-sm text-accent underline underline-offset-4"
              >
                Visa efterhandsanalys (AAR)
              </a>
              <ExportScenario load={() => getPackage(scenarioId)} />
              <ResetScenario
                backToBasic={scenario.mode !== scenario.start_mode}
                onReset={handleReset}
              />
            </div>
            {scenario.background && (
              <div className="basis-full">
                <Background text={scenario.background} />
              </div>
            )}
          </SituationBar>

          {scenario.question && <Question text={scenario.question} />}

          <Feature name="turn_steps">
            <SectionTitle>Steg i draget</SectionTitle>
          </Feature>
          <TurnStepper phase={phase} />

          {error && <p className="text-red-400">{error}</p>}

          {/* Tom när båda är avslagna i läget. */}
          <div className="grid items-start gap-8 empty:hidden lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
            <Feature name="indicators">
              <IndicatorMeters
                key={`indicators-${resets}`}
                indicators={scenario.indicators}
                turn={scenario.current_turn}
                canAdd
                suggestions={[...suggestionsFor(null), ...staleFacts()]}
                onAdd={(indicator) => runAndReload(() => createIndicator(scenarioId, indicator))}
                onChange={handleChangeIndicator}
                onDelete={handleDeleteIndicatorChange}
              />
            </Feature>
            <Feature name="facts">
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
            </Feature>
          </div>

          {hasCards && (
            <EventDeck
              key={resets}
              cards={turnCards}
              actors={scenario.actors}
              turnOpen={turnOpen}
              cardsLeft={scenario.cards_left}
              onDraw={() => runAndReload(() => drawCard(scenarioId))}
              onReturn={(cardId) => runAndReload(() => returnCard(cardId))}
            />
          )}

          <div className="space-y-4">
            <GmEvents events={turnEvents} />
            <Improvise
              key={`improvise-${resets}`}
              scenario={scenario}
              turnOpen={turnOpen}
              onSave={runAndReload}
            />
          </div>

          {hasOwnMap && <OwnMap zones={scenario.zones} />}

          {/* Med karta: kartan till vänster och spelet till höger. Utan karta: hela bredden. */}
          <div
            className={hasMap ? 'grid items-start gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]' : ''}
          >
            {hasMap && (
              <section className="lg:sticky lg:top-6 lg:[@media(min-height:700px)]:top-52 xl:[@media(min-height:700px)]:top-36">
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

            <div className="space-y-8">
              <section className="@container">
                <SectionTitle>Aktörer</SectionTitle>
                {scenario.actors.length === 0 && (
                  <p className="text-muted">Inga aktörer än. Det behövs minst två.</p>
                )}
                {scenario.actors.length >= MIN_ACTORS && !revealed && (
                  <RevealActions
                    key={`${scenario.current_turn}-${resets}`}
                    count={readyCount}
                    total={scenario.actors.length}
                    onReveal={() => runAndDeselect(() => revealActions(scenarioId))}
                  />
                )}
                <div className="grid items-start gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
                  {scenario.actors.map((actor) => (
                    <ActorColumn
                      key={`${actor.id}-${scenario.current_turn}-${resets}`} // nytt drag ger tomma formulär
                      actor={actor}
                      actions={turnActions.filter((action) => action.actor_id === actor.id)}
                      cards={turnCards}
                      tokens={scenario.tokens}
                      zones={scenario.zones}
                      moves={moves}
                      facts={scenario.facts}
                      selection={selection}
                      onSelect={setSelection}
                      canAdjudicate={canAdjudicate}
                      onCreateAction={(action) =>
                        runAndDeselect(() => createAction(scenarioId, action))
                      }
                      onUpdateAction={handleUpdateAction}
                      onAdjudicate={(id, strong) => runAndReload(() => adjudicateAction(id, strong))}
                      onReopen={(id, reason) => runAndDeselect(() => reopenAction(id, reason))}
                      onRestoreCapability={(id, reason) =>
                        runAndReload(() => restoreCapability(id, reason))
                      }
                      onAddInsight={handleAddInsight}
                      onAddFact={handleAddFact}
                      onRevokeFact={handleRevokeFact}
                      indicators={scenario.indicators}
                      onChangeIndicator={handleChangeIndicator}
                      onDeleteIndicatorChange={handleDeleteIndicatorChange}
                      suggestionsFor={suggestionsFor}
                      onDeleteCounter={(id) => runAndReload(() => deleteCounter(id))}
                    />
                  ))}
                </div>
              </section>

              <TurnStatus
                phase={phase}
                actors={scenario.actors}
                turnActions={turnActions}
                skippedIds={scenario.skipped_actor_ids}
                onNextTurn={() => runAndDeselect(() => nextTurn(scenarioId))}
              />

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

              {/* Aktörerna är låsta när spelet har startat. Äldre scenarier kan ha för få. */}
              {scenario.actors.length < MIN_ACTORS && turnOpen && (
                <ActorForm
                  usedColors={scenario.actors.map((actor) => actor.color)}
                  onAdd={handleAddActor}
                />
              )}
            </div>
          </div>
        </main>
      </ModeContext>
    </AiContext>
  )
}

export default ScenarioView
