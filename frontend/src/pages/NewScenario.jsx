import { useEffect, useRef, useState } from 'react'
import { createScenario, getMapTemplates } from '../api.js'
import Button from '../components/Button.jsx'
import ModePicker from '../components/ModePicker.jsx'
import ConfirmButton from '../components/ConfirmButton.jsx'
import MapPicker from '../components/MapPicker.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SetupActors from '../components/SetupActors.jsx'
import SetupReview from '../components/SetupReview.jsx'
import SetupSteps from '../components/SetupSteps.jsx'
import TextField from '../components/TextField.jsx'
import ZoneFields from '../components/ZoneFields.jsx'
import {
  SETUP_STEPS,
  firstOpenStep,
  newDraft,
  problemIn,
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

  const openStep = firstOpenStep(draft)
  const step = Math.min(wantedStep, openStep)

  function change(fields) {
    const next = { ...draft, ...fields }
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
    if (step === 1) formRef.current.querySelector('input').focus()
  }, [step])

  // Webbläsaren frågar innan sidan laddas om eller stängs.
  useEffect(() => {
    const warn = (event) => {
      if (keptDraft) event.preventDefault()
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])

  function handleMap(id) {
    const map = maps.find((template) => template.id === id) ?? null
    change({ map, zones: zonesOf(map) })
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

  return (
    <main className="mx-auto max-w-6xl space-y-6">
      <h1 className="font-mono text-3xl font-bold">Nytt scenario</h1>
      <SetupSteps step={step} openStep={openStep} />
      <form ref={formRef} onSubmit={handleSubmit} className="panel space-y-5 p-6">
        <SectionTitle>{SETUP_STEPS[step - 1]}</SectionTitle>
        {step === 1 && (
          <>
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
            <MapPicker maps={maps} value={draft.map?.id ?? null} onChange={handleMap} />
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
        {step === 3 && <SetupActors draft={draft} onChange={change} />}
        {step === LAST_STEP && (
          <>
            <SetupReview draft={draft} />
            <ModePicker value={draft.mode} onChange={(mode) => change({ mode })} />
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
  )
}

export default NewScenario
