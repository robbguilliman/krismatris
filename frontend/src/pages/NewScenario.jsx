import { useEffect, useRef, useState } from 'react'
import { readCode } from '../accessCode.js'
import { AiContext } from '../aiContext.js'
import {
  createDetails,
  createScenario,
  fillSketch,
  getAiSetup,
  getMapTemplates,
  suggestMap,
} from '../api.js'
import Button from '../components/Button.jsx'
import ModePicker from '../components/ModePicker.jsx'
import ConfirmButton from '../components/ConfirmButton.jsx'
import DetailsPlan from '../components/DetailsPlan.jsx'
import DetailsReview from '../components/DetailsReview.jsx'
import MapPicker from '../components/MapPicker.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SetupActors from '../components/SetupActors.jsx'
import SetupAi from '../components/SetupAi.jsx'
import SetupReview from '../components/SetupReview.jsx'
import SetupSteps from '../components/SetupSteps.jsx'
import TextField from '../components/TextField.jsx'
import ZoneFields from '../components/ZoneFields.jsx'
import {
  SETUP_STEPS,
  canSuggestActors,
  canSuggestMap,
  capitalize,
  fillDraft,
  fillMap,
  firstOpenStep,
  newDraft,
  onlyActors,
  problemIn,
  toAiDraft,
  toScenario,
  zonesOf,
} from '../components/setupDraft.js'

const LAST_STEP = SETUP_STEPS.length

// Finns kvar när man går till en annan sida och tillbaka, men inte när sidan laddas om.
// null = inget är ifyllt.
let keptDraft = null

// Förberedelserna för ett nytt scenario, i fyra steg. Inget sparas förrän spelet startas.
// wantedStep kommer från adressen, så att bakåtknappen går ett steg bakåt.
function NewScenario({ wantedStep }) {
  const [draft, setDraft] = useState(() => keptDraft ?? newDraft())
  const [maps, setMaps] = useState([])
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState(null)
  const formRef = useRef(null)
  const [aiSetup, setAiSetup] = useState(null) // modeller och priser, null = inte hämtat
  const [filled, setFilled] = useState(null) // { step, names }, det som AI:n fyllde i senast
  const [mapNote, setMapNote] = useState(null) // vad AI:n senast föreslog för kartan
  const [reviewing, setReviewing] = useState(false) // AI:ns detaljer granskas

  const loadAi = async () => setAiSetup(await getAiSetup())

  // Utan sparad kod skulle frågan om spelledarkoden komma direkt, även för den som inte vill ha AI.
  useEffect(() => {
    if (readCode()) getAiSetup().then(setAiSetup).catch(() => {})
  }, [])

  const openStep = firstOpenStep(draft)
  const step = Math.min(wantedStep, openStep)

  function change(fields) {
    // keptDraft är alltid det senaste, även när svaret från AI:n dröjer.
    const next = { ...(keptDraft ?? draft), ...fields }
    keptDraft = next
    setDraft(next)
    setError(null)
  }

  useEffect(() => {
    getMapTemplates()
      .then(setMaps)
      .catch((err) => setError(err.message))
  }, [])

  useEffect(() => {
    window.scrollTo(0, 0)
    // Utan att rulla, så att rutan för AI-hjälpen ovanför syns på en liten skärm.
    if (step === 1) formRef.current.querySelector('input').focus({ preventScroll: true })
  }, [step])

  // Webbläsaren frågar innan sidan laddas om eller stängs.
  useEffect(() => {
    const warn = (event) => {
      if (keptDraft) event.preventDefault()
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])

  // Alla ger kostnaden, som visas vid knappen. Har utkastet kastats under tiden är det null.
  async function handleFill() {
    setFilled(null)
    try {
      const sketch = await fillSketch(toAiDraft(draft))
      if (keptDraft) {
        const result = fillDraft(keptDraft, sketch, maps)
        change(result.changes)
        setFilled({ step: 1, names: result.filled })
      }
      return sketch.cost
    } finally {
      loadAi().catch(() => {}) // även ett misslyckat svar kan ha kostat något
    }
  }

  async function handleSuggestActors() {
    setFilled(null)
    try {
      const sketch = await fillSketch(toAiDraft(draft))
      if (keptDraft) {
        const result = fillDraft(keptDraft, onlyActors(sketch), maps, { withMap: false })
        change(result.changes)
        setFilled({ step: 3, names: result.filled })
      }
      return sketch.cost
    } finally {
      loadAi().catch(() => {})
    }
  }

  async function handleSuggestMap() {
    setMapNote(null)
    try {
      const suggestion = await suggestMap(toAiDraft(draft))
      if (keptDraft) {
        const changes = fillMap(keptDraft, suggestion, maps)
        if (changes) change(changes)
        setMapNote(
          !changes
            ? 'Ni bytte karta medan AI:n svarade, så förslaget användes inte.'
            : [
                suggestion.reason && `${capitalize(changes.map.name)}: ${suggestion.reason}`,
                changes.zones.length > 0 && 'Läs igenom zonerna nedanför och ändra det som inte stämmer.',
              ]
                .filter(Boolean)
                .join(' '),
        )
      }
      return suggestion.cost
    } finally {
      loadAi().catch(() => {})
    }
  }

  async function handleDetails() {
    try {
      const details = await createDetails(toAiDraft(draft))
      if (keptDraft) {
        change({ details })
        showDetails(true)
      }
      return details.cost
    } finally {
      loadAi().catch(() => {})
    }
  }

  function showDetails(show) {
    setReviewing(show)
    window.scrollTo(0, 0)
  }

  function handleMap(id) {
    const map = maps.find((template) => template.id === id) ?? null
    change({ map, zones: zonesOf(map), mapChosen: true })
    setMapNote(null)
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setError(null)
    if (step < LAST_STEP) {
      const problem = problemIn(step, draft)
      if (problem) setError(problem)
      else window.location.hash = `#/nytt/${step + 1}`
      return
    }
    setStarting(true)
    try {
      const scenario = await createScenario(toScenario(draft))
      keptDraft = null
      // Ersätter sidan i historiken, så att bakåtknappen inte leder till ett tomt formulär.
      window.location.replace(`#/scenarios/${scenario.id}`)
    } catch (err) {
      setError(err.message)
      setStarting(false)
    }
  }

  function handleCancel() {
    keptDraft = null
    window.location.hash = '#/'
  }

  const aiFields = {
    model: draft.aiModel,
    onModel: (aiModel) => change({ aiModel }),
    onOpen: loadAi,
  }

  if (reviewing && draft.details && step === LAST_STEP) {
    return (
      <main className="mx-auto max-w-6xl space-y-6">
        <h1 className="font-mono text-3xl font-bold">Nytt scenario</h1>
        <div className="panel p-6">
          <DetailsReview
            details={draft.details}
            onSaved={() => {
              keptDraft = null // nu finns allt i mallen
            }}
            onEdit={() => showDetails(false)}
          />
        </div>
      </main>
    )
  }

  return (
    <AiContext value={{ status: aiSetup && { ...aiSetup, model: draft.aiModel } }}>
      <main className="mx-auto max-w-6xl space-y-6">
        <h1 className="font-mono text-3xl font-bold">Nytt scenario</h1>
        <SetupSteps step={step} openStep={openStep} />
        <form ref={formRef} onSubmit={handleSubmit} className="panel space-y-5 p-6">
          <SectionTitle>{SETUP_STEPS[step - 1]}</SectionTitle>
          {step === 1 && (
            <>
              <SetupAi
                {...aiFields}
                title="Scenariot med AI (valfritt)"
                kind="sketch"
                wait="Det tar 10 till 20 sekunder."
                onAsk={handleFill}
                disabled={
                  maps.length === 0 ||
                  ![draft.theme, draft.title, draft.background, draft.question].some((text) => text.trim())
                }
              >
                <p className="text-sm">
                  Skriv ett tema, eller fyll i det ni redan vet. AI:n fyller i det som är tomt: titel,
                  bakgrund, analysfråga, karta, aktörer och mål. Det ni själva har skrivit ändras
                  aldrig. Skriv inte in känsliga uppgifter, texten skickas till Anthropic.
                </p>
                <TextField
                  label="Tema eller kort utkast"
                  value={draft.theme}
                  onChange={(theme) => change({ theme })}
                  placeholder="Till exempel: strömavbrott i en kuststad under en valrörelse"
                  maxLength={2000}
                  multiline
                />
                {filled?.step === 1 && (
                  <p role="status" className="border border-accent bg-accent/10 p-3">
                    {filled.names.length > 0
                      ? `AI:n har fyllt i ${filled.names.join(', ')}. Läs igenom varje steg och ändra det som inte stämmer.`
                      : 'Allt var redan ifyllt.'}
                  </p>
                )}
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
            </>
          )}
          {step === 2 && (
            <>
              <SetupAi
                {...aiFields}
                title="Karta och zoner med AI (valfritt)"
                kind="map"
                wait="Det tar 10 till 20 sekunder."
                onAsk={handleSuggestMap}
                disabled={maps.length === 0 || !canSuggestMap(draft)}
              >
                <p className="text-sm">
                  AI:n läser det ni skrev i steg 1 och föreslår en karta, vad zonerna heter och vilka
                  argument de stöder. Har ni redan valt karta fyller den bara i zonerna. Det ni själva
                  har valt eller skrivit ändras aldrig.
                </p>
                {mapNote && (
                  <p role="status" className="border border-accent bg-accent/10 p-3 wrap-anywhere">
                    {mapNote}
                  </p>
                )}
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
                value={draft.mapChosen ? (draft.map?.id ?? null) : undefined}
                onChange={handleMap}
              />
              {!draft.mapChosen && (
                <p className="text-sm text-muted">Väljer ni inget spelar ni utan karta i appen.</p>
              )}
              {draft.map?.fixed && (
                <p className="text-sm text-muted">
                  Platserna heter A1 till H6, så att ni kan säga var något är. Ni bestämmer själva
                  vad de betyder.
                </p>
              )}
              {draft.zones.length > 0 && (
                <ZoneFields zones={draft.zones} onChange={(zones) => change({ zones })} />
              )}
            </>
          )}
          {step === 3 && (
            <>
              <SetupAi
                {...aiFields}
                title="Aktörerna med AI (valfritt)"
                kind="sketch"
                wait="Det tar 10 till 20 sekunder."
                onAsk={handleSuggestActors}
                disabled={!canSuggestActors(draft)}
              >
                <p className="text-sm">
                  AI:n fyller i de namn, mål och dolda mål som är tomma. Har ni inte valt antal
                  aktörer föreslår den det också. Det ni själva har skrivit ändras aldrig.
                </p>
                {filled?.step === 3 && (
                  <p role="status" className="border border-accent bg-accent/10 p-3">
                    {filled.names.length > 0
                      ? `AI:n har fyllt i ${filled.names.join(' och ')}. Läs igenom och ändra det som inte stämmer.`
                      : 'Allt var redan ifyllt.'}
                  </p>
                )}
                {!canSuggestActors(draft) && (
                  <p className="text-sm text-muted">Alla aktörer är ifyllda.</p>
                )}
              </SetupAi>
              <SetupActors draft={draft} onChange={change} />
            </>
          )}
          {step === LAST_STEP && (
            <>
              <SetupReview draft={draft} />
              <ModePicker value={draft.mode} onChange={(mode) => change({ mode })} />
              <SetupAi
                {...aiFields}
                title="Detaljerna med AI (valfritt)"
                kind="details"
                wait="Det tar ungefär en halv minut. Stanna kvar på sidan."
                onAsk={handleDetails}
              >
                <p className="text-sm">
                  AI:n lägger till det som saknas. Ni granskar allt innan det sparas som en mall.
                  {draft.details && ' Ett nytt klick ersätter det senaste förslaget.'}
                </p>
                <DetailsPlan draft={draft} />
                {draft.details && (
                  <div className="flex flex-wrap items-center gap-3">
                    <Button secondary type="button" onClick={() => showDetails(true)}>
                      Visa AI:ns senaste förslag
                    </Button>
                    <span className="text-sm text-muted">
                      Det ni har ändrat i utkastet efteråt finns inte med där.
                    </span>
                  </div>
                )}
              </SetupAi>
            </>
          )}

          {error && (
            <p role="alert" className="whitespace-pre-line text-red-400">
              {error}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-line pt-5">
            <Button disabled={starting}>
              {step === LAST_STEP ? 'Starta spelet' : `Nästa: ${SETUP_STEPS[step]}`}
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
            {step === LAST_STEP
              ? 'När spelet har startat går det inte att ändra scenariot, kartan eller aktörerna. Fakta och indikatorer lägger ni till i spelet.'
              : 'Inget sparas förrän ni startar spelet. Laddar ni om sidan innan dess försvinner texten.'}
          </p>
        </form>
      </main>
    </AiContext>
  )
}

export default NewScenario
