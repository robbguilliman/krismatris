import { useEffect, useState } from 'react'
import { createScenario, getScenarios } from '../api.js'
import Button from '../components/Button.jsx'
import TextField from '../components/TextField.jsx'
import SectionTitle from '../components/SectionTitle.jsx'

function ScenarioList() {
  const [scenarios, setScenarios] = useState(null) // null = inte hämtat än
  const [title, setTitle] = useState('')
  const [background, setBackground] = useState('')
  const [question, setQuestion] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getScenarios()
      .then(setScenarios)
      .catch((err) => setError(err.message))
  }, [])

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
    <main className="grid gap-10 lg:grid-cols-2">
      <section>
        <SectionTitle as="h1">Scenarier</SectionTitle>
        {scenarios?.length === 0 && (
          <p className="mt-4 text-muted">Inga scenarier än. Skapa det första.</p>
        )}
        <ul className="mt-4 space-y-3">
          {scenarios?.map((scenario) => (
            <li key={scenario.id}>
              <a
                href={`#/scenarios/${scenario.id}`}
                className="block border border-l-4 border-line border-l-accent bg-panel p-4 hover:border-accent"
              >
                <span className="font-mono text-lg font-bold">{scenario.title}</span>
                <span className="ml-3 font-mono text-sm text-accent">Drag {scenario.current_turn}</span>
                {scenario.question && (
                  <span className="mt-1 block">{scenario.question}</span>
                )}
              </a>
            </li>
          ))}
        </ul>
      </section>

      <form onSubmit={handleSubmit} className="panel space-y-3 p-6">
        <SectionTitle>Nytt scenario</SectionTitle>
        <TextField label="Titel" value={title} onChange={setTitle} required />
        <TextField label="Bakgrund" value={background} onChange={setBackground} multiline />
        <TextField label="Analysfråga" value={question} onChange={setQuestion} multiline />
        <Button disabled={saving}>Skapa scenario</Button>
        {error && <p className="text-red-400">{error}</p>}
      </form>
    </main>
  )
}

export default ScenarioList
