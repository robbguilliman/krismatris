import { useEffect, useRef, useState } from 'react'
import { createScenario } from '../api.js'
import Button from './Button.jsx'
import SectionTitle from './SectionTitle.jsx'
import TextField from './TextField.jsx'

// focusCount ökar varje gång någon trycker på "Nytt scenario". Då hamnar man i Titel.
function ScenarioForm({ focusCount, onCancel }) {
  const [title, setTitle] = useState('')
  const [background, setBackground] = useState('')
  const [question, setQuestion] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const formRef = useRef(null)

  useEffect(() => {
    formRef.current.scrollIntoView({ block: 'nearest' })
    formRef.current.querySelector('input').focus()
  }, [focusCount])

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    setError(null)
    try {
      const scenario = await createScenario({ title, background, question })
      window.location.hash = `#/scenarios/${scenario.id}` // öppna det nya scenariot
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  return (
    <form ref={formRef} onSubmit={handleSubmit} className="panel space-y-3 p-6">
      <SectionTitle>Nytt scenario</SectionTitle>
      <TextField
        label="Titel"
        value={title}
        onChange={setTitle}
        placeholder="Till exempel: Värmebölja i storstaden"
        required
      />
      <TextField
        label="Bakgrund"
        value={background}
        onChange={setBackground}
        placeholder="Vad har hänt? Var, när och vilka berörs?"
        multiline
      />
      <TextField
        label="Analysfråga"
        value={question}
        onChange={setQuestion}
        placeholder="Hur påverkas … när …?"
        multiline
      />
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={saving}>Skapa scenario</Button>
        <Button secondary type="button" onClick={onCancel}>
          Avbryt
        </Button>
      </div>
      {error && <p className="text-red-400">{error}</p>}
      <p className="text-sm text-muted">
        Efter att scenariot skapats lägger ni till 2–4 aktörer med mål och färg.
      </p>
    </form>
  )
}

export default ScenarioForm
