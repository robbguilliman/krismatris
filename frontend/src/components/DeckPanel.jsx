import { useCallback, useState } from 'react'
import { getDeck, getDeckFile } from '../api.js'
import Button from './Button.jsx'
import MethodNote from './MethodNote.jsx'
import PrintDeck from './PrintDeck.jsx'
import { fileName, saveFile } from './saveFile.js'

// Vad som ska med i presentationen och filerna. Nyckeln skickas till servern som include.
const CONTENTS = [
  ['data', 'Speldata'],
  ['data,ai', 'Speldata och AI-analys'],
  ['ai', 'Bara AI-analys'],
]

// Visar och sparar efterhandsanalysen som bilder. Alla format har samma bilder.
// hasAnalysis är sant när minst en del av AI-analysen är godkänd.
function DeckPanel({ report, hasAnalysis }) {
  const { scenario } = report
  const [chosen, setChosen] = useState('data')
  const include = hasAnalysis ? chosen : 'data'
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [printing, setPrinting] = useState(null) // leken som skrivs ut
  const [noteOpen, setNoteOpen] = useState(false)
  const hasInsights = report.turns.some(({ insights }) => insights.length > 0)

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

  // Webbläsaren tillåter bara helskärm direkt vid ett klick. Nekas det visas bilderna i fönstret.
  function present() {
    document.documentElement.requestFullscreen?.().catch(() => {})
    window.location.hash = `#/scenarios/${scenario.id}/presentation/${include}`
  }

  const download = (ending) =>
    run(async () => {
      const file = await getDeckFile(scenario.id, ending, include)
      saveFile(fileName(`${scenario.title} analys`, ending), file, file.type)
    })

  const closePrint = useCallback(() => setPrinting(null), [])

  return (
    <div className="panel space-y-4 p-5">
      <fieldset>
        <legend className="mb-1 font-mono text-accent">Innehåll</legend>
        {CONTENTS.map(([key, name]) => (
          <label
            key={key}
            className={`mr-6 inline-flex items-center gap-2 ${hasAnalysis || key === 'data' ? '' : 'text-muted'}`}
          >
            <input
              type="radio"
              name="deck-content"
              checked={include === key}
              disabled={!hasAnalysis && key !== 'data'}
              onChange={() => setChosen(key)}
              className="size-4 accent-accent"
            />
            {name}
          </label>
        ))}
        {!hasAnalysis && (
          <p className="mt-1 text-sm text-muted">
            AI-analysen går att välja när minst en del av den är godkänd.
          </p>
        )}
      </fieldset>
      <div className="flex flex-wrap items-center gap-3">
        <Button type="button" onClick={present}>
          Presentera
        </Button>
        <Button
          secondary
          type="button"
          disabled={busy}
          onClick={() => run(async () => setPrinting(await getDeck(scenario.id, include)))}
        >
          Spara som PDF
        </Button>
        <Button secondary type="button" disabled={busy} onClick={() => download('pptx')}>
          Ladda ner PowerPoint
        </Button>
        <Button secondary type="button" disabled={busy} onClick={() => download('md')}>
          Ladda ner Markdown
        </Button>
      </div>
      <div className="space-y-1 text-sm text-muted">
        <p>
          Alla format har samma bilder. Argumenten står i anteckningarna i PowerPoint och Markdown.
          Spara slutsatserna först, så kommer de med.
        </p>
        {report.has_secret_goals && !scenario.goals_revealed && (
          <p>De dolda målen är inte avslöjade och kommer inte med.</p>
        )}
        {hasInsights && <p>Insikterna som ni har sparat under spelet kommer med och visas för alla.</p>}
      </div>
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
      <details onToggle={(event) => setNoteOpen(event.currentTarget.open)}>
        <summary className="cursor-pointer text-sm text-accent underline underline-offset-4">
          Ändra texten om metod och begränsningar
        </summary>
        <div className="mt-3">{noteOpen && <MethodNote scenarioId={scenario.id} />}</div>
      </details>
      {printing && <PrintDeck deck={printing} onDone={closePrint} />}
    </div>
  )
}

export default DeckPanel
