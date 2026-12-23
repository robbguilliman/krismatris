import { useEffect, useRef, useState } from 'react'
import { readCode } from '../accessCode.js'
import { AiContext } from '../aiContext.js'
import {
  createDetails,
  createScenario,
  fillSketch,
  getAiSetup,
  getMapTemplates,
  importScenario,
  previewImport,
  suggestMap,
  updateTemplate,
} from '../api.js'
import AiSettings from '../components/AiSettings.jsx'
import Button from '../components/Button.jsx'
import ConfirmButton from '../components/ConfirmButton.jsx'
import CustomMapUpload from '../components/CustomMapUpload.jsx' // egen kartbild
import DetailsPlan from '../components/DetailsPlan.jsx'
import MapPicker from '../components/MapPicker.jsx'
import ModePicker from '../components/ModePicker.jsx'
import SavedTemplate from '../components/SavedTemplate.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SetupActors from '../components/SetupActors.jsx'
import SetupAi from '../components/SetupAi.jsx'
import SetupDetails from '../components/SetupDetails.jsx'
import SetupReview from '../components/SetupReview.jsx'
import SetupSteps from '../components/SetupSteps.jsx'
import TextField from '../components/TextField.jsx'
import ToolDialog from '../components/ToolDialog.jsx'
import ZoneFields from '../components/ZoneFields.jsx'
import { fileName, saveFile } from '../components/saveFile.js'
import {
  SETUP_STEPS,
  capitalize,
  detailProblem,
  firstOpenStep,
  forgetDraft,
  newDraft,
  problemIn,
  readDraft,
  readHistory,
  stepOfError,
  toPackage,
  toScenario,
  usedZones,
  writeDraft,
  zonesOf,
} from '../components/setupDraft.js'
import { remember, undoLast } from '../components/setupHistory.js'
import {
  actorsRequest,
  blankParts,
  canRedoMap,
  canSuggestActors,
  canSuggestMap,
  canSuggestScenario,
  detailsRequest,
  filledParts,
  hasActors,
  mapRequest,
  scenarioRequest,
  takeActors,
  takeDetails,
  takeMap,
  takeScenario,
} from '../components/setupSuggestions.js'

const LAST_STEP = SETUP_STEPS.length

// Förberedelserna för ett nytt scenario, i fem steg. Inget sparas förrän spelet startas eller
// scenariot sparas som mall. wantedStep kommer från adressen, så att bakåtknappen går ett steg bakåt.
function NewScenario({ wantedStep }) {
  const [draft, setDraft] = useState(() => readDraft() ?? newDraft())
  const [lastChange, setLastChange] = useState(() => readHistory().at(-1) ?? null) // går att ångra
  const [maps, setMaps] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [problem, setProblem] = useState(null) // { part, text }, det som stoppade steg 4
  const [template, setTemplate] = useState(null) // mallen när den är sparad
  const [savedChanges, setSavedChanges] = useState(false) // true = en redigerad mall sparades över
  const [aiSetup, setAiSetup] = useState(null) // modeller och priser, null = inte hämtat
  const [aiSettingsOpen, setAiSettingsOpen] = useState(false)
  const [notes, setNotes] = useState({}) // vad AI:n gjorde senast i varje steg och del
  const formRef = useRef(null)

  const loadAi = async () => setAiSetup(await getAiSetup())

  // Utan sparad kod skulle frågan om spelledarkoden komma direkt, även för den som inte vill ha AI.
  useEffect(() => {
    if (readCode()) getAiSetup().then(setAiSetup).catch(() => {})
  }, [])

  const openStep = firstOpenStep(draft)
  const step = Math.min(wantedStep, openStep)

  function show(next, history) {
    writeDraft(next, history)
    setDraft(next)
    setLastChange(history.at(-1) ?? null)
    setError(null)
    setProblem(null)
  }

  function change(fields, byAi = false) {
    // readDraft() är alltid det senaste, även när svaret från AI:n dröjer.
    const before = readDraft() ?? draft
    const next = { ...before, ...fields }
    show(next, remember(readHistory(), before, next, byAi))
  }

  function handleUndo() {
    const history = readHistory()
    const { step: changedStep } = history.at(-1)
    show(undoLast(history, readDraft()), history.slice(0, -1))
    setNotes({})
    window.location.hash = `#/nytt/${changedStep}` // visar det som ändrades
  }

  useEffect(() => {
    getMapTemplates()
      .then(setMaps)
      .catch((err) => setError(err.message))
  }, [])

  useEffect(() => {
    window.scrollTo(0, 0)
    // Utan att rulla, så att rutan för AI-hjälpen ovanför syns på en liten skärm.
    if (step === 1) formRef.current?.querySelector('input').focus({ preventScroll: true })
  }, [step])

  // Webbläsaren frågar innan sidan laddas om eller stängs.
  useEffect(() => {
    const warn = (event) => {
      if (readDraft()) event.preventDefault()
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])

  // Frågar AI:n och lägger in svaret. key säger var texten om resultatet visas. takeAnswer ger
  // { changes, filled } eller null, se setupSuggestions.js. Ger kostnaden, som visas vid knappen.
  async function askAi(key, call, takeAnswer, describe) {
    const before = readDraft() ?? draft
    const setNote = (text) => setNotes((old) => ({ ...old, [key]: text }))
    setNote(null)
    try {
      const answer = await call(before)
      // Utkastet kan ha kastats medan AI:n svarade.
      const current = readDraft()
      if (current?.id === before.id) {
        const result = takeAnswer(current, before, answer)
        if (result) change(result.changes, true)
        setNote(describe(result, answer))
      }
      return answer.cost
    } finally {
      loadAi().catch(() => {}) // även ett misslyckat svar kan ha kostat något
    }
  }

  const describeFilled = ({ filled }) =>
    filled.length > 0
      ? `Skrivet av AI:n: ${filled.join(', ')}. Läs igenom och ändra det som inte stämmer.`
      : 'Inget ändrades.'

  const askScenario = (redo) =>
    askAi(
      'scenario',
      (before) => fillSketch(scenarioRequest(before, redo)),
      (...drafts) => takeScenario(...drafts, redo),
      describeFilled,
    )

  const askActors = (redo) =>
    askAi(
      'actors',
      (before) => fillSketch(actorsRequest(before, redo)),
      (...drafts) => takeActors(...drafts, redo),
      (result) =>
        describeFilled(result) +
        (redo && filledParts(readDraft()).length > 0
          ? ' Texterna i steg 4 kan handla om de gamla aktörerna.'
          : ''),
    )

  const askMap = (redo) =>
    askAi(
      'map',
      (before) => suggestMap(mapRequest(before, redo)),
      (...drafts) => takeMap(...drafts, redo, maps),
      (result, answer) => {
        if (!result) return 'Ni ändrade kartan medan AI:n svarade, så förslaget användes inte.'
        const { map, zones } = result.changes
        return [
          answer.reason && `${capitalize(map.name)}: ${answer.reason}`,
          zones.length > 0 && 'Läs igenom zonerna nedanför och ändra det som inte stämmer.',
        ]
          .filter(Boolean)
          .join(' ')
      },
    )

  const askDetails = (key, parts, redo) =>
    askAi(
      key,
      (before) => createDetails(detailsRequest(before, parts, redo)),
      (...drafts) => takeDetails(...drafts, redo),
      describeFilled,
    )

  function handleMap(id) {
    if (id === 'custom') {
      const overlay = draft.mapOverlay || 'blank'
      const map = overlay === 'none' ? null : (maps.find((option) => option.id === overlay) ?? null)
      change({ customMap: true, map, zones: [], mapChosen: true, mapByAi: false })
      setNotes((old) => ({ ...old, map: null }))
      return
    }
    const map = maps.find((option) => option.id === id) ?? null
    change({ customMap: false, map, zones: zonesOf(map), mapChosen: true, mapByAi: false })
    setNotes((old) => ({ ...old, map: null }))
  }

  function handleCustomMap({ mapImageId, mapOverlay }) {
    const map =
      mapOverlay === 'none' ? null : (maps.find((option) => option.id === mapOverlay) ?? null)
    change({ customMap: true, mapImageId, mapOverlay, map, zones: [], mapChosen: true, mapByAi: false })
  }

  async function run(work) {
    setBusy(true)
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  const asFile = () => new Blob([JSON.stringify(toPackage(draft))])

  const handleSave = () =>
    run(async () => {
      setTemplate(await importScenario(asFile()))
      forgetDraft() // nu finns allt i mallen
      window.scrollTo(0, 0)
    })

  const handleDownload = () =>
    run(async () => {
      const { text } = await previewImport(asFile())
      saveFile(fileName(draft.title, 'txt'), text, 'text/plain')
    })

  function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    if (step < LAST_STEP) {
      const stopped = problemIn(step, draft)
      setProblem(step === 4 ? detailProblem(draft) : null)
      setError(stopped)
      if (!stopped) window.location.hash = `#/nytt/${step + 1}`
      return
    }
    if (draft.editing) {
      run(async () => {
        setTemplate(await updateTemplate(draft.editing.key, asFile()))
        setSavedChanges(true)
        forgetDraft() // nu finns allt i mallen
        window.scrollTo(0, 0)
      })
      return
    }
    run(async () => {
      const scenario = await createScenario(toScenario(draft))
      forgetDraft()
      // Ersätter sidan i historiken, så att bakåtknappen inte leder till ett tomt formulär.
      window.location.replace(`#/scenarios/${scenario.id}`)
    })
  }

  function handleCancel() {
    forgetDraft()
    window.location.hash = '#/'
  }

  const aiFields = {
    model: draft.aiModel,
    onModel: (aiModel) => change({ aiModel }),
  }
  const errorStep = step === LAST_STEP && error ? stepOfError(error) : null
  const { editing } = draft

  if (template) {
    return (
      <main className="mx-auto max-w-6xl space-y-6">
        <h1 className="font-mono text-3xl font-bold">
          {savedChanges ? 'Redigera mall' : 'Nytt scenario'}
        </h1>
        <div className="panel p-6">
          <SavedTemplate template={template} changed={savedChanges} />
        </div>
      </main>
    )
  }

  return (
    <AiContext value={{ status: aiSetup && { ...aiSetup, model: draft.aiModel } }}>
      <main className="mx-auto max-w-6xl space-y-6">
        <h1 className="font-mono text-3xl font-bold">
          {editing ? 'Redigera mall' : 'Nytt scenario'}
        </h1>
        {editing && (
          <p className="text-sm text-muted">
            Du ändrar den egna mallen <strong className="text-ink">{editing.title}</strong>.
            Ändringarna sparas först i sista steget.
          </p>
        )}
        <SetupSteps step={step} openStep={openStep} />
        <form ref={formRef} onSubmit={handleSubmit} className="panel space-y-5 p-6">
          <SectionTitle>{SETUP_STEPS[step - 1]}</SectionTitle>
          {step === 1 && (
            <>
              <SetupAi
                {...aiFields}
                onOpen={loadAi}
                onSettings={() => setAiSettingsOpen(true)}
                title="Scenariot med AI (valfritt)"
                what="scenariot"
                kind="sketch"
                wait="Det tar 10 till 20 sekunder."
                note={notes.scenario}
                onAsk={askScenario}
                canSuggest={
                  canSuggestScenario(draft) &&
                  [draft.theme, draft.title, draft.background, draft.question, draft.timeScale].some(
                    (text) => text.trim(),
                  )
                }
                replaces={
                  [draft.title, draft.background, draft.question, draft.timeScale].some((text) =>
                    text.trim(),
                  )
                    ? 'Titeln, bakgrunden, analysfrågan och tidsramen'
                    : null
                }
              >
                <p className="text-sm">
                  Skriv ett tema, eller fyll i det ni redan vet. AI:n fyller i det som är tomt av
                  titel, bakgrund, analysfråga och tidsram. Kartan, aktörerna och detaljerna får egna
                  knappar i nästa steg. Skriv inte in känsliga uppgifter, texten skickas till Anthropic.
                </p>
                <TextField
                  label="Tema eller kort utkast"
                  value={draft.theme}
                  onChange={(theme) => change({ theme })}
                  placeholder="Till exempel: strömavbrott i en kuststad under en valrörelse"
                  maxLength={2000}
                  multiline
                />
              </SetupAi>
              <TextField
                label="Titel"
                value={draft.title}
                onChange={(title) => change({ title })}
                placeholder="Till exempel: Värmebölja i storstaden"
                maxLength={120}
                required
              />
              <TextField
                label="Bakgrund"
                value={draft.background}
                onChange={(background) => change({ background })}
                placeholder="Vad har hänt? Var, när och vilka berörs?"
                maxLength={5000}
                multiline
              />
              <TextField
                label="Analysfråga"
                value={draft.question}
                onChange={(question) => change({ question })}
                placeholder="Hur påverkas … när …?"
                maxLength={500}
                multiline
              />
              <div className="space-y-1">
                <TextField
                  label="Tidsram (valfritt)"
                  value={draft.timeScale}
                  onChange={(timeScale) => change({ timeScale })}
                  placeholder="Till exempel: Varje drag är ca 6 timmar. Drag 1: fredag kväll."
                  maxLength={300}
                />
                <p className="text-sm text-muted">
                  Hjälper spelare och spelledare att bedöma vad som hinns med i ett drag. Under
                  spelet kan du även sätta en egen tidsetikett för varje drag.
                </p>
              </div>
            </>
          )}
          {step === 2 && (
            <>
              <SetupAi
                {...aiFields}
                onOpen={loadAi}
                onSettings={() => setAiSettingsOpen(true)}
                title="Karta och zoner med AI (valfritt)"
                what="kartan"
                kind="map"
                wait="Det tar 10 till 20 sekunder."
                note={notes.map}
                onAsk={askMap}
                canSuggest={maps.length > 0 && canSuggestMap(draft)}
                replaces={
                  canRedoMap(draft)
                    ? draft.mapByAi
                      ? 'Kartan och zonerna'
                      : 'Zonernas namn och vad de stöder'
                    : null
                }
              >
                <p className="text-sm">
                  AI:n läser det ni skrev i steg 1 och föreslår en karta, vad zonerna heter och vilka
                  argument de stöder. Har ni valt kartan själva byter den aldrig ut den.
                </p>
                {!canSuggestMap(draft) && (
                  <p className="text-sm text-muted">
                    {draft.zones.length > 0
                      ? 'Alla zoner är ifyllda.'
                      : 'Den här kartan har inga zoner att fylla i.'}
                  </p>
                )}
              </SetupAi>
              {/* undefined = inget är valt, så att ingen karta inte ser ut som ett val. */}
              <MapPicker
                maps={maps}
                allowCustom
                value={draft.customMap ? 'custom' : draft.mapChosen ? (draft.map?.id ?? null) : undefined}
                onChange={handleMap}
              />
              {draft.customMap && (
                <CustomMapUpload
                  imageId={draft.mapImageId}
                  overlay={draft.mapOverlay}
                  zones={usedZones(draft)}
                  onChange={handleCustomMap}
                />
              )}
              {!draft.mapChosen && (
                <p className="text-sm text-muted">Väljer ni inget spelar ni utan karta i appen.</p>
              )}
              {!draft.customMap && draft.map?.fixed && (
                <p className="text-sm text-muted">
                  Platserna heter A1 till H6, så att ni kan säga var något är. Ni bestämmer själva
                  vad de betyder.
                </p>
              )}
              {!draft.customMap && draft.zones.length > 0 && (
                <ZoneFields zones={draft.zones} onChange={(zones) => change({ zones })} />
              )}
            </>
          )}
          {step === 3 && (
            <>
              <SetupAi
                {...aiFields}
                onOpen={loadAi}
                onSettings={() => setAiSettingsOpen(true)}
                title="Aktörerna med AI (valfritt)"
                what="aktörerna"
                kind="actors"
                wait="Det tar 10 till 30 sekunder."
                note={notes.actors}
                onAsk={askActors}
                canSuggest={canSuggestActors(draft)}
                replaces={hasActors(draft) ? 'Alla namn, mål, dolda mål och förmågekort' : null}
              >
                <p className="text-sm">
                  AI:n fyller i de namn, mål, dolda mål och förmågekort som är tomma. Har ni inte valt
                  antal aktörer föreslår den det också.
                </p>
                {!canSuggestActors(draft) && (
                  <p className="text-sm text-muted">Alla aktörer är ifyllda.</p>
                )}
              </SetupAi>
              <SetupActors draft={draft} onChange={change} />
            </>
          )}
          {step === 4 && (
            <>
              <p className="max-w-3xl">
                Allt här är valfritt. Det ni hoppar över går att lägga till när spelet har startat.
              </p>
              <SetupAi
                {...aiFields}
                onOpen={loadAi}
                onSettings={() => setAiSettingsOpen(true)}
                title="Alla detaljer med AI (valfritt)"
                what="alla detaljer"
                kind={blankParts(draft).length === 1 ? 'part' : 'details'}
                redoKind={filledParts(draft).length === 1 ? 'part' : 'details'}
                wait="Det tar ungefär en halv minut."
                note={notes.details}
                onAsk={(redo) =>
                  askDetails('details', redo ? filledParts(draft) : blankParts(draft), redo)
                }
                canSuggest={blankParts(draft).length > 0}
                replaces={filledParts(draft).length > 0 ? 'Alla detaljer som är ifyllda' : null}
              >
                <p className="text-sm">
                  AI:n skapar delarna som är tomma. Vill ni bara ha en av dem använder ni knappen vid
                  den delen.
                </p>
                <DetailsPlan draft={draft} />
              </SetupAi>
              <SetupDetails
                draft={draft}
                onChange={change}
                notes={notes}
                problem={problem}
                onAsk={askDetails}
                ai={aiFields}
              />
            </>
          )}
          {step === LAST_STEP && (
            <>
              <SetupReview draft={draft} />
              <ModePicker value={draft.mode} onChange={(mode) => change({ mode })} />
              {draft.mode === 'grund' && (
                <p className="text-sm">
                  I grundläget visas inte förmågekort, händelsekort, indikatorer och startfakta. De
                  följer med och visas om ni byter till fullt läge.
                </p>
              )}
            </>
          )}

          {error && !problem && (
            <p role="alert" className="whitespace-pre-line text-red-400">
              {error}{' '}
              {errorStep && (
                <a href={`#/nytt/${errorStep}`} className="text-accent underline underline-offset-4">
                  Till steg {errorStep}
                </a>
              )}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-line pt-5">
            <Button disabled={busy}>
              {step < LAST_STEP
                ? `Nästa: ${SETUP_STEPS[step]}`
                : editing
                  ? 'Spara ändringarna'
                  : 'Starta spelet'}
            </Button>
            {step > 1 && (
              <Button
                secondary
                type="button"
                onClick={() => {
                  window.location.hash = `#/nytt/${step - 1}`
                }}
              >
                Tillbaka
              </Button>
            )}
            {step === LAST_STEP && (
              <>
                <Button secondary type="button" disabled={busy} onClick={handleSave}>
                  {editing ? 'Spara som ny mall' : 'Spara som mall'}
                </Button>
                <Button secondary type="button" disabled={busy} onClick={handleDownload}>
                  Ladda ner som text
                </Button>
              </>
            )}
            {lastChange && (
              <Button secondary type="button" disabled={busy} onClick={handleUndo}>
                Ångra {lastChange.label}
              </Button>
            )}
            <div className="sm:ml-auto">
              <ConfirmButton
                label="Avbryt"
                confirmLabel="Ja, kasta utkastet"
                note="Det ni har skrivit försvinner."
                onConfirm={handleCancel}
              />
            </div>
          </div>
          <p className="text-sm text-muted">
            {step === LAST_STEP && editing
              ? 'Bara nya omgångar får ändringarna. Omgångar som redan är startade ändras inte. Starta ett nytt spel från mallen på startsidan. Spara som ny mall behåller originalet.'
              : step === LAST_STEP
                ? 'När spelet har startat går det inte att ändra scenariot, kartan eller aktörerna. En mall går att spela flera gånger. Textfilen innehåller de dolda målen, så dela den inte med spelarna.'
                : 'Inget sparas förrän ni startar spelet eller sparar en mall i sista steget. Laddar ni om sidan innan dess försvinner texten.'}
          </p>
        </form>
        {/* ligger utanför formuläret så att AI-nyckelns formulär inte nästlas */}
        <ToolDialog
          label="AI-inställningar"
          open={aiSettingsOpen}
          onClose={() => setAiSettingsOpen(false)}
        >
          <SectionTitle>AI-inställningar</SectionTitle>
          {aiSettingsOpen && <AiSettings onChanged={() => loadAi().catch(() => {})} />}
        </ToolDialog>
      </main>
    </AiContext>
  )
}

export default NewScenario
