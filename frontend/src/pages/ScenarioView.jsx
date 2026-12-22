import { useCallback, useRef, useState } from 'react' // agy: useCallback för utskrift av spelarblad
import { AiContext } from '../aiContext.js'
import {
  adjudicateAction,
  clearAnnotations,
  confirmToken,
  createAction,
  createActor,
  createAnnotation,
  createCapability,
  createFact,
  createIndicator,
  createIndicatorChange,
  createInsight,
  createNote,
  deleteAnnotation,
  deleteCounter,
  deleteFact,
  deleteIndicatorChange,
  deleteInsight,
  deleteNote,
  drawCard,
  getPackage,
  getPlayerSheet, // agy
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
  updateInsight,
  updateNote,
} from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'
import ActorList from '../components/ActorList.jsx'
import AiPanel from '../components/AiPanel.jsx'
import Background from '../components/Background.jsx'
import Crosshair from '../components/Crosshair.jsx'
import CustomMapUpload from '../components/CustomMapUpload.jsx' // agy: egen kartbild i omgången
import DecisionTimer from '../components/DecisionTimer.jsx' // agy: mjuk beslutstimer
import EventDeck from '../components/EventDeck.jsx'
import FinishGame from '../components/FinishGame.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import GmMenu from '../components/GmMenu.jsx'
import HowToPlay from '../components/HowToPlay.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import InputModeToggle from '../components/InputModeToggle.jsx'
import Button from '../components/Button.jsx'
import Improvise from '../components/Improvise.jsx'
import InsightButton from '../components/InsightButton.jsx'
import NoteForm from '../components/NoteForm.jsx'
import NoteList from '../components/NoteList.jsx'
import { kindLabel } from '../components/insightKinds.js'
import InviteLinks from '../components/InviteLinks.jsx'
import LevelSuggestions from '../components/LevelSuggestions.jsx'
import MainLine from '../components/MainLine.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import OwnMap from '../components/OwnMap.jsx'
import PrintSheet from '../components/PrintSheet.jsx' // agy
import Question from '../components/Question.jsx'
import SituationFacts from '../components/SituationFacts.jsx'
import SituationSummary from '../components/SituationSummary.jsx'
import StaleFacts from '../components/StaleFacts.jsx'
import StepPath from '../components/StepPath.jsx'
import TabBar from '../components/TabBar.jsx'
import Timeline from '../components/Timeline.jsx'
import ToolDialog from '../components/ToolDialog.jsx'
import ToolList from '../components/ToolList.jsx'
import TurnSummary from '../components/TurnSummary.jsx'
import TurnTimeEditor from '../components/TurnTimeEditor.jsx' // agy: valfri tidsetikett per drag
import SectionTitle from '../components/SectionTitle.jsx'
import {
  currentStep,
  isTurnDecided,
  mainChoice,
  nextOpen,
  openActors,
  reachedStep,
} from '../components/gmStep.js'
import { useRoomSound } from '../components/roomSound.js'
import { useInputMode } from '../components/inputMode.js'
import { GM_VIEW } from '../components/soundSettings.js'
import { withLabels } from '../components/moveLabels.js'
import {
  COUNTER,
  DECIDE,
  DONE,
  isRevealed,
  missingActors,
  phaseOf,
  SITUATION,
  WRITE,
} from '../components/turnPhase.js'
import { tabClass } from '../components/viewTabs.js'
import { isOn, ModeContext } from '../features.js'
import { useAiStatus, useGmScenario } from '../useGmScenario.js'

const MIN_ACTORS = 2
// Tre kolumner som rullas var för sig. På en smal skärm löses de upp (contents), och en flik visas
// i taget.
const COLUMN = 'min-w-0 max-lg:contents lg:space-y-5 lg:overflow-y-auto lg:p-5'
const HEADING = 'font-mono text-2xl font-bold max-sm:text-xl'
const STEP_HEADINGS = {
  [WRITE]: 'Vad gör aktören?',
  [COUNTER]: 'Vad talar emot?',
  [DECIDE]: 'En handling i taget',
}

function ScenarioView({ scenarioId }) {
  const { scenario, error, setError, gone, runAndReload } = useGmScenario(scenarioId)
  useRoomSound(scenario, GM_VIEW)
  const ai = useAiStatus(scenarioId, gone ? undefined : scenario?.revision)
  const [resets, setResets] = useState(0) // ingår i key, så att allt börjar om tomt
  const [doneShifts, setDoneShifts] = useState([]) // ändringar vars förslag är hanterade
  // Markören som väntar på ett klick på kartan: { tokenId, actionId } eller null.
  // actionId är handlingen som flytten hör till, om den valdes på ett handlingskort.
  const [selection, setSelection] = useState(null)
  const [pickedId, setPickedId] = useState(null) // aktören som visas, null = den första som är kvar
  // Hur långt spelledaren har gått i draget: { turn, step }. null = ta steget från det som är sparat.
  const [progress, setProgress] = useState(null)
  const [lookBack, setLookBack] = useState(null) // ett tidigare steg som visas, annars null
  const [tool, setTool] = useState(null) // rutan som är öppen, se ToolDialog
  const [bigMap, setBigMap] = useState(false)
  const [drawingMap, setDrawingMap] = useState(false) // agy: ritläge på kartan
  const [slotElement, setSlotElement] = useState(null) // huvudknappens plats, se MainAction
  const [armed, setArmed] = useState(null) // skydd mot oavsiktligt dubbelklick på oåterkalleliga övergångar
  const [mainBusy, setMainBusy] = useState(false)
  const [tab, setTab] = useState('draget') // fliken på en smal skärm
  const [playerSheet, setPlayerSheet] = useState(null) // agy: spelarbladet som skrivs ut
  const [nextTurnLabel, setNextTurnLabel] = useState('') // agy: valfri tidsetikett för nästa drag
  const [inputMode, setInputMode] = useInputMode(scenarioId, { detectLocalOnly: true })
  const waitForPlayers = inputMode === 'own'
  const closePlayerSheet = useCallback(() => setPlayerSheet(null), []) // agy
  const workRef = useRef(null)
  const mapRef = useRef(null)

  if (gone) return <MissingRun />
  if (!scenario) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar scenario'}</p>
  }

  const turnActions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  const pastActions = scenario.actions.filter((action) => action.turn < scenario.current_turn)
  const turnOpen = turnActions.every((action) => action.success === null)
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

  // Ett nytt drag börjar alltid med Läget. När sidan öppnas gäller det som är sparat.
  if (progress?.turn !== scenario.current_turn) {
    const start = progress ? SITUATION : reachedStep(scenario, turnActions)
    setProgress({ turn: scenario.current_turn, step: start })
  }
  const step = currentStep(scenario, turnActions, progress?.step ?? SITUATION)
  const view = lookBack !== null && lookBack < step ? lookBack : step
  const shown =
    scenario.actors.find((actor) => actor.id === pickedId) ??
    openActors(scenario, turnActions, step)[0] ??
    scenario.actors[0]
  // Valet sparas, så att aktören inte byts medan du skriver.
  if (shown && shown.id !== pickedId) setPickedId(shown.id)
  const showsActors = view === WRITE || view === COUNTER || view === DECIDE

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

  const toTop = () =>
    requestAnimationFrame(() => {
      workRef.current?.scrollTo(0, 0)
      window.scrollTo(0, 0)
    })

  function goTo(nextStep) {
    setSelection(null)
    setLookBack(null)
    setProgress({ turn: scenario.current_turn, step: nextStep })
    const [first] = openActors(scenario, turnActions, nextStep)
    if (first) setPickedId(first.id)
    toTop()
  }

  // Aktören visas i de mellersta stegen. Från Läget går klicket till Handlingar, och från Klart
  // till handlingen så som den avgjordes.
  function pickActor(id) {
    setSelection(null) // en påbörjad flytt hör till handlingen som visades
    setPickedId(id)
    if (view === COUNTER) {
      document.getElementById(`aktor-${id}`).scrollIntoView({ block: 'start' })
      return
    }
    if (view === SITUATION && step === SITUATION) {
      setProgress({ turn: scenario.current_turn, step: WRITE })
    } else if (view === SITUATION || view === DONE) {
      setLookBack(step === DONE ? DECIDE : null)
    }
    toTop()
  }

  async function handleReveal() {
    setMainBusy(true)
    try {
      if (await runAndDeselect(() => revealActions(scenarioId))) goTo(COUNTER)
    } finally {
      setMainBusy(false)
    }
  }

  async function handleNextTurn() {
    setMainBusy(true)
    try {
      const label = nextTurnLabel.trim()
      const body = label ? { turn_label: label } : undefined
      if (!(await runAndDeselect(() => nextTurn(scenarioId, body)))) return
      setNextTurnLabel('')
      setPickedId(null)
      setLookBack(null)
      toTop()
    } finally {
      setMainBusy(false)
    }
  }

  function openReport() {
    window.scrollTo(0, 0)
    window.location.hash = `#/scenarios/${scenarioId}/report`
  }

  async function handleFinish() {
    if (await runAndDeselect(() => updateScenario(scenarioId, { status: 'finished' }))) openReport()
  }

  // Det som huvudknappen gör, se mainChoice.
  function run(what) {
    if (what.back) setLookBack(null)
    else if (what.step) goTo(what.step)
    else if (what.actor) pickActor(what.actor)
    else if (what.reveal) handleReveal()
    else if (what.nextTurn) handleNextTurn()
    else if (what.finish) setTool('avsluta')
    else if (what.closing) openReport()
  }

  // Efter en sparad handling visas nästa aktör som inte har lämnat in (i en-skärmsläge eller för
  // aktörer som spelledaren själv styr).
  async function handleCreateAction(action) {
    const saved = await runAndDeselect(() => createAction(scenarioId, action))
    const others = openActors(scenario, turnActions, step).filter(({ id }) => id !== action.actor_id)
    const pool = waitForPlayers ? others.filter((actor) => actor.gm_controlled) : others
    const next = nextOpen(scenario, pool, action.actor_id)
    if (saved && view === WRITE && step === WRITE && next) pickActor(next.id)
    return saved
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
      setProgress(null)
      setLookBack(null)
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

  function insightHeading({ kind, turn, action_id }) {
    const parts = [kindLabel(kind), `Drag ${turn}`]
    if (action_id) parts.push(actorNameOf(action_id))
    return parts.join(' · ')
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

  const showsFacts = isOn(scenario, 'facts')
  const showsIndicators = isOn(scenario, 'indicators')
  const on = (id) => tabClass(tab, id)
  const tabs = [
    {
      id: 'draget',
      label: 'Draget',
      content: turnActions.map(({ id, counter_count: count }) => `${id}-${count}`).join(),
    },
    (hasMap || hasOwnMap) && { id: 'karta', label: 'Karta' },
    (showsFacts || showsIndicators) && { id: 'laget', label: 'Läget' },
    { id: 'mer', label: 'Mer' },
  ].filter(Boolean)

  const choice = mainChoice({ scenario, turnActions, step, view, shown, waitForPlayers })
  const confirmKey = choice.run?.reveal
    ? `reveal-${scenario.current_turn}`
    : choice.run?.nextTurn
      ? `next-${scenario.current_turn}`
      : null
  const isArmed = Boolean(confirmKey) && armed === confirmKey
  const mainStatus = isArmed
    ? choice.run?.reveal
      ? 'Bekräfta att du vill visa handlingarna.'
      : `Bekräfta att du vill starta drag ${scenario.current_turn + 1}.`
    : choice.status
  const mainHint = isArmed
    ? choice.run?.reveal
      ? 'Handlingarna visas på projektorn och spelarna kan inte längre ändra dem.'
      : `Drag ${scenario.current_turn} låses permanent och går inte att återöppna.`
    : choice.hint
  const skip = choice.skip?.asButton ? (
    <Button secondary type="button" onClick={() => run(choice.skip.run)}>
      {choice.skip.label}
    </Button>
  ) : choice.skip && (
    <button
      type="button"
      onClick={() => run(choice.skip.run)}
      className="text-sm text-muted underline underline-offset-4 hover:text-ink"
    >
      {choice.skip.label}
    </button>
  )
  // Bara aktören som visas får huvudknappen, och bara i steget som gäller.
  const finished = scenario.status === 'finished'
  const usesForm = !finished && view === step && (view === WRITE || view === DECIDE)
  const slot = slotElement && usesForm ? { element: slotElement, skip } : null

  const isFirst = scenario.actions.length === 0
  const hasSide = hasMap || hasOwnMap || showsFacts || showsIndicators
  const enlarged = hasMap && (bigMap || Boolean(selection?.actionId))
  let columns = 'lg:grid-cols-[13rem_minmax(0,1fr)]'
  if (enlarged) columns = 'lg:grid-cols-[13rem_minmax(0,5fr)_minmax(0,7fr)]'
  else if (hasSide) columns = 'lg:grid-cols-[13rem_minmax(0,1fr)_minmax(17rem,24rem)]'

  const suggestions = (
    <div className="space-y-3 empty:hidden">
      {suggestionsFor(null)}
      <StaleFacts
        scenario={scenario}
        usedIds={usedFactIds}
        onRevoke={handleRevokeFact}
        onDelete={(id) => runAndReload(() => deleteFact(id))}
      />
    </div>
  )
  // Samma inställningar till alla rutor, se ToolDialog.
  const dialog = (id, label) => ({
    label,
    open: tool === id,
    error,
    onClose: () => setTool((open) => (open === id ? null : open)),
  })

  return (
    <AiContext value={ai}>
      <ModeContext value={scenario.mode}>
        <main className="max-lg:pb-44 lg:grid lg:h-dvh lg:grid-rows-[auto_minmax(0,1fr)_auto]">
          <h1 className="sr-only">{scenario.title}</h1>
          <header className="flex flex-wrap items-center gap-x-5 gap-y-2 border-b border-line bg-panel px-5 py-2.5 max-lg:mb-5 max-lg:border max-sm:px-3">
            <a
              href="#/"
              aria-label="Till startsidan"
              title="Till startsidan"
              className="max-lg:hidden"
            >
              <Crosshair />
            </a>
            <p className="font-mono text-xl font-bold whitespace-nowrap text-accent">
              DRAG {scenario.current_turn}
              {scenario.turn_labels?.[String(scenario.current_turn)] && (
                <span className="ml-2 text-sm font-normal text-ink">
                  · {scenario.turn_labels[String(scenario.current_turn)]}
                </span>
              )}
            </p>
            <StepPath
              step={step}
              view={view}
              onView={(number) => {
                setLookBack(number === step ? null : number)
                setTab('draget')
                toTop()
              }}
            />
            {/* relative: rutan till Inställningar och Timer placeras under raden */}
            <div className="relative flex flex-wrap items-center gap-3 max-lg:basis-full lg:ml-auto">
              {!finished && (
                <DecisionTimer
                  scenario={scenario}
                  onChange={(patch) => runAndReload(() => updateScenario(scenarioId, patch))}
                />
              )}
              <div className="max-md:hidden">
                <Button secondary type="button" onClick={openProjector}>
                  Visa projektorn
                </Button>
              </div>
              {!finished && (
                <Button secondary type="button" onClick={() => setTool('avsluta')}>
                  Avsluta spelet
                </Button>
              )}
              <GmMenu
                scenario={scenario}
                onTool={setTool}
                onSwitchMode={(reason) => runAndReload(() => switchToFullMode(scenarioId, reason))}
                loadPackage={() => getPackage(scenarioId)}
                onPrintSheet={async () => {
                  // agy
                  setError(null)
                  try {
                    setPlayerSheet(await getPlayerSheet(scenarioId))
                  } catch (err) {
                    setError(err.message)
                  }
                }}
                onReset={handleReset}
              />
            </div>
          </header>

          <div
            className={`flex flex-col gap-5 lg:grid lg:min-h-0 lg:grid-rows-[minmax(0,1fr)] lg:gap-0 lg:divide-x lg:divide-line ${columns}`}
          >
            <div className="min-w-0 max-lg:contents lg:space-y-3 lg:overflow-y-auto lg:px-3 lg:py-3">
              <div className={on('draget')}>
                <ActorList
                  actors={scenario.actors}
                  actionsOf={actionsOf}
                  shownId={showsActors ? shown?.id : null}
                  onPick={pickActor}
                />
              </div>
              <div className={`lg:border-t lg:border-line lg:pt-3 ${on('mer')}`}>
                <ToolList noteCount={scenario.notes.length} onOpen={setTool} />
              </div>
            </div>

            {/* Mitten: bara ett steg i taget. Formulären döljs, så att halvskriven text finns kvar. */}
            <div ref={workRef} className={COLUMN}>
              <div className={on('draget')}>
                <section hidden={view !== SITUATION} className="max-w-4xl space-y-6">
                  <div>
                    <h2 className={HEADING}>Läs upp läget för gruppen</h2>
                    <p className="mt-1 text-muted">{scenario.title}</p>
                  </div>
                  <GmEvents events={turnEvents} />
                  {!finished && (
                    <TurnTimeEditor
                      key={`${scenario.current_turn}-${scenario.turn_labels?.[String(scenario.current_turn)] ?? ''}`}
                      scenario={scenario}
                      onSave={(patch) => runAndReload(() => updateScenario(scenarioId, patch))}
                    />
                  )}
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
                  {scenario.question && (
                    <Question text={scenario.question}>
                      {scenario.background && (
                        <Background text={scenario.background} startOpen={isFirst} />
                      )}
                    </Question>
                  )}
                  {!scenario.question && scenario.background && (
                    <div className="panel px-6 py-4">
                      <Background text={scenario.background} startOpen={isFirst} />
                    </div>
                  )}
                  {/* Aktörerna är låsta när spelet har startat. Äldre scenarier kan ha för få. */}
                  {scenario.actors.length < MIN_ACTORS && turnOpen && (
                    <ActorForm
                      usedColors={scenario.actors.map((actor) => actor.color)}
                      onAdd={handleAddActor}
                    />
                  )}
                  {scenario.current_turn === 1 && (
                    <p className="text-sm text-muted">
                      Ska spelarna skriva på egna mobiler eller datorer? Öppna <strong>Bjud in spelare</strong>{' '}
                      bland verktygen.
                    </p>
                  )}
                </section>

                <div hidden={!showsActors} className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <h2 className={HEADING}>
                      {view === WRITE && waitForPlayers
                        ? 'Handlingar från spelarna'
                        : STEP_HEADINGS[view]}
                    </h2>
                    {view === WRITE && (
                      <InputModeToggle value={inputMode} onChange={setInputMode} />
                    )}
                  </div>
                  {scenario.actors.map((actor) => (
                    <div
                      key={actor.id}
                      id={`aktor-${actor.id}`}
                      hidden={view !== COUNTER && actor !== shown}
                      data-actor-panel
                    >
                      <ActorColumn
                        key={`${scenario.current_turn}-${resets}`} // nytt drag ger tomma formulär
                        actor={actor}
                        actors={scenario.actors}
                        actions={actionsOf(actor)}
                        turnActions={turnActions}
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
                        countering={view === COUNTER}
                        hideDecision={revealed && view !== DECIDE}
                        deciding={view === DECIDE}
                        waitForPlayer={waitForPlayers && !actor.gm_controlled}
                        slot={actor === shown ? slot : null}
                        formStatus={`Skriv handlingen för ${actor.name}.`}
                        formHint={choice.hint}
                        onCreateAction={handleCreateAction}
                        onRestoreCapability={(id, reason) =>
                          runAndReload(() => restoreCapability(id, reason))
                        }
                      />
                    </div>
                  ))}
                </div>

                {view === DONE && (
                  <section className="max-w-4xl space-y-4">
                    <h2 className={HEADING}>Det här hände i draget</h2>
                    <TurnSummary
                      scenario={scenario}
                      turnActions={turnActions}
                      note={phaseOf(scenario).instruction}
                      onWrite={pickActor}
                    />
                    {!finished && (
                      <div className="panel space-y-1.5 px-4 py-3">
                        <label className="block text-sm text-muted">
                          Tidsetikett för drag {scenario.current_turn + 1} (valfritt)
                          <input
                            type="text"
                            maxLength={60}
                            value={nextTurnLabel}
                            onChange={(event) => setNextTurnLabel(event.target.value)}
                            placeholder="Till exempel: Dag 2, morgon eller Vecka 2"
                            className="mt-1 block w-full max-w-md border border-line bg-night px-3 py-1.5 font-mono text-sm text-ink"
                          />
                        </label>
                        {scenario.time_scale && (
                          <p className="text-xs text-muted">Tidsram: {scenario.time_scale}</p>
                        )}
                      </div>
                    )}
                  </section>
                )}
              </div>
            </div>

            {hasSide && (
              <div className={COLUMN}>
                {hasMap && (
                  <section ref={mapRef} className={`lg:scroll-mt-5 ${on('karta')}`}>
                    <div className="mb-3 flex items-center justify-between gap-3">
                      <h2 className="font-mono font-bold">Karta</h2>
                      <div className="flex items-center gap-2">
                        {!drawingMap && (
                          <Button
                            secondary
                            type="button"
                            onClick={() => {
                              setDrawingMap(true)
                              setSelection(null)
                              setBigMap(true)
                            }}
                          >
                            Rita
                          </Button>
                        )}
                        <div className="max-lg:hidden">
                          <Button
                            secondary
                            type="button"
                            onClick={() => {
                              setBigMap(!enlarged)
                              if (enlarged) setSelection(null)
                            }}
                          >
                            {enlarged ? 'Förminska' : 'Förstora'}
                          </Button>
                        </div>
                      </div>
                    </div>
                    <Map
                      key={resets}
                      tokens={scenario.tokens}
                      annotations={scenario.annotations}
                      zones={scenario.zones}
                      mapTemplate={scenario.map_template}
                      mapImageId={scenario.map_image_id}
                      mapOverlay={scenario.map_overlay}
                      zoneHelp
                      compact={!enlarged}
                      moveRule={moveRule}
                      neutralOpen={turnActions.length === 0}
                      selection={selection}
                      onSelect={setSelection}
                      actors={scenario.actors}
                      onMoveToken={handleMoveToken}
                      onConfirmToken={(id, confirmed) =>
                        runAndReload(() => (confirmed ? confirmToken(id) : hideToken(id)))
                      }
                      drawing={drawingMap}
                      onDrawingChange={setDrawingMap}
                      onCreateAnnotation={(annotation) =>
                        runAndReload(() => createAnnotation(scenarioId, annotation))
                      }
                      onDeleteAnnotation={(id) => runAndReload(() => deleteAnnotation(id))}
                      onClearAnnotations={() => runAndReload(() => clearAnnotations(scenarioId))}
                    />
                  </section>
                )}
                {hasOwnMap && (
                  <div className={on('karta')}>
                    <OwnMap zones={scenario.zones} />
                  </div>
                )}
                <div className={`space-y-4 ${on('laget')}`}>
                  <SituationSummary
                    scenario={scenario}
                    onFacts={() => setTool('fakta')}
                    onIndicators={() => setTool('indikatorer')}
                  />
                  {showsIndicators && suggestions}
                </div>
              </div>
            )}
          </div>

          {/* Huvudknappen, alltid på samma plats. Formuläret som gäller lägger sin knapp i den första
              rutan, se MainAction. Då döljs den andra. */}
          <div
            className={`border-t-2 border-accent bg-panel px-5 py-3 max-lg:fixed max-lg:inset-x-0 max-lg:bottom-[calc(3.5rem+env(safe-area-inset-bottom))] max-lg:z-30 max-sm:px-3 max-sm:py-2 ${
              error ? '' : on('draget')
            }`}
          >
            {error && (
              <p role="alert" className="mb-2 border border-red-400 p-2 text-red-400">
                {error}
              </p>
            )}
            <div aria-live="polite">
              <div ref={setSlotElement} className="peer" />
              <div className="peer-not-empty:hidden">
                <MainLine
                  status={mainStatus}
                  hint={mainHint}
                  skip={
                    isArmed ? (
                      <Button secondary type="button" onClick={() => setArmed(null)}>
                        Avbryt
                      </Button>
                    ) : (
                      skip
                    )
                  }
                >
                  {choice.label && (
                    <Button
                      type="button"
                      disabled={mainBusy}
                      onClick={() => {
                        if (confirmKey && !isArmed) {
                          setArmed(confirmKey)
                          return
                        }
                        setArmed(null)
                        run(choice.run)
                      }}
                    >
                      {isArmed ? `Bekräfta: ${choice.label}` : choice.label}
                    </Button>
                  )}
                </MainLine>
              </div>
            </div>
          </div>

          <TabBar tabs={tabs} active={tab} onChange={setTab} />

          <ToolDialog {...dialog('ingrip', 'Ingrip')}>
            <Improvise
              key={`improvise-${resets}`}
              scenario={scenario}
              turnOpen={turnOpen}
              onSave={runAndReload}
            />
          </ToolDialog>
          <ToolDialog {...dialog('anteckningar', 'Anteckningar')}>
            <SectionTitle>Anteckningar</SectionTitle>
            <p className="text-sm text-muted">
              Bara du ser dem. De kommer aldrig med på projektorn eller i efterhandsanalysen.
            </p>
            <NoteForm onAdd={(text) => runAndReload(() => createNote(scenarioId, text))} />
            <NoteList
              label="Mina anteckningar"
              notes={scenario.notes}
              empty="Inga anteckningar än."
              headingOf={({ turn }) => (turn === null ? 'Tidigare' : `Drag ${turn}`)}
              onSave={(id, { text }) => runAndReload(() => updateNote(id, text))}
              onDelete={(id) => runAndReload(() => deleteNote(id))}
            />
            <Feature name="insights">
              <SectionTitle>Insikter</SectionTitle>
              <p className="text-sm text-muted">
                En lärdom, risk eller fråga. Insikterna kommer med i efterhandsanalysen.
              </p>
              {/* agy: relative så att Popover öppnas under knappen, inte nedanför dialogen */}
              <div className="relative">
                <InsightButton onAdd={handleAddInsight} />
              </div>
              <NoteList
                label="Insikter"
                notes={scenario.insights}
                empty="Inga insikter än."
                headingOf={insightHeading}
                onSave={(id, changes) => runAndReload(() => updateInsight(id, changes))}
                onDelete={(id) => runAndReload(() => deleteInsight(id))}
              />
            </Feature>
          </ToolDialog>
          <ToolDialog {...dialog('tidigare', 'Tidigare drag')}>
            {!finished && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <Button secondary type="button" onClick={openReport}>
                  Analysen hittills
                </Button>
                <p className="text-sm text-muted">För en paus. Spelet avslutas inte.</p>
              </div>
            )}
            <Timeline
              actors={scenario.actors}
              actions={pastActions}
              cards={scenario.cards}
              events={scenario.events.filter((event) => event.turn < scenario.current_turn)}
              moves={moves}
              facts={scenario.facts}
              indicators={scenario.indicators}
              turnLabels={scenario.turn_labels}
              onUpdateAction={handleUpdateAction}
              onAddInsight={handleAddInsight}
            />
          </ToolDialog>
          <ToolDialog {...dialog('hjalp', 'Så spelar ni')}>
            <HowToPlay mode={scenario.mode} inDialog />
          </ToolDialog>
          <ToolDialog {...dialog('avsluta', 'Avsluta spelet')}>
            <FinishGame
              scenario={scenario}
              turnActions={turnActions}
              decided={isTurnDecided(scenario, turnActions)}
              onFinish={handleFinish}
              onCancel={() => setTool(null)}
            />
          </ToolDialog>
          <ToolDialog {...dialog('bjudin', 'Bjud in spelare')}>
            <SectionTitle>Bjud in spelare</SectionTitle>
            {/* Länkarna hämtas först när rutan öppnas. key: en ny aktör ger en ny hämtning */}
            {tool === 'bjudin' && (
              <InviteLinks key={scenario.actors.length} scenarioId={scenarioId} />
            )}
          </ToolDialog>
          <ToolDialog {...dialog('ai', 'AI och kostnad')}>
            <AiPanel onUpdate={(changes) => runAndReload(() => updateAi(scenarioId, changes))} />
          </ToolDialog>
          <ToolDialog {...dialog('egen-karta', 'Egen kartbild')}>
            <CustomMapUpload
              imageId={scenario.map_image_id}
              overlay={scenario.map_overlay || 'none'}
              zones={scenario.zones}
              canRemove
              onChange={({ mapImageId, mapOverlay }) =>
                runAndReload(() =>
                  updateScenario(scenarioId, { map_image_id: mapImageId, map_overlay: mapOverlay }),
                )
              }
              onRemove={() =>
                runAndReload(() =>
                  updateScenario(scenarioId, { map_image_id: null, map_overlay: 'none' }),
                )
              }
            />
          </ToolDialog>
          {showsIndicators && (
            <ToolDialog {...dialog('indikatorer', 'Indikatorer')}>
              <IndicatorMeters
                key={`indicators-${resets}`}
                indicators={scenario.indicators}
                turn={scenario.current_turn}
                canAdd
                suggestions={tool === 'indikatorer' && suggestions}
                onAdd={(indicator) => runAndReload(() => createIndicator(scenarioId, indicator))}
                onChange={handleChangeIndicator}
                onDelete={handleDeleteIndicatorChange}
              />
            </ToolDialog>
          )}
          {showsFacts && (
            <ToolDialog {...dialog('fakta', 'Läget')}>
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
            </ToolDialog>
          )}
          {/* agy */}
          {playerSheet && <PrintSheet sheet={playerSheet} onDone={closePlayerSheet} />}
        </main>
      </ModeContext>
    </AiContext>
  )
}

export default ScenarioView
