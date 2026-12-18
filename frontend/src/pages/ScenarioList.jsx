import { useEffect, useState } from 'react'
import { createScenario, getScenarios } from '../api.js'
import TextField from '../components/TextField.jsx'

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
        <h1 className="font-mono text-2xl">Scenarier</h1>
        {scenarios?.length === 0 && (
          <p className="mt-4 text-neutral-400">Inga scenarier än. Skapa det första.</p>
        )}
        <ul className="mt-4 space-y-3">
          {scenarios?.map((scenario) => (
            <li key={scenario.id}>
              <a
                href={`#/scenarios/${scenario.id}`}
                className="block rounded border border-neutral-800 bg-neutral-900 p-4 hover:border-neutral-500"
              >
                <span className="font-mono text-lg">{scenario.title}</span>
                <span className="ml-3 text-sm text-neutral-400">Drag {scenario.current_turn}</span>
                {scenario.question && (
                  <span className="mt-1 block text-sm text-neutral-300">{scenario.question}</span>
                )}
              </a>
            </li>
          ))}
        </ul>
      </section>

      <form onSubmit={handleSubmit} className="space-y-3">
        <h2 className="font-mono text-2xl">Nytt scenario</h2>
        <TextField label="Titel" value={title} onChange={setTitle} required />
        <TextField label="Bakgrund" value={background} onChange={setBackground} multiline />
        <TextField label="Analysfråga" value={question} onChange={setQuestion} multiline />
        <button
          disabled={saving}
          className="rounded bg-neutral-100 px-4 py-2 font-mono text-neutral-950 disabled:opacity-50"
        >
          Skapa scenario
        </button>
        {error && <p className="text-red-400">{error}</p>}
      </form>
    </main>
  )
}

export default ScenarioList
