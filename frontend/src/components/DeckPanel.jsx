import { useCallback, useState } from 'react'
import { getDeck, getDeckFile } from '../api.js'
import Button from './Button.jsx'
import MethodNote from './MethodNote.jsx'
import PrintDeck from './PrintDeck.jsx'
import { fileName, saveFile } from './saveFile.js'

// Källorna som går att ta med, i den ordning de visas. Nycklarna skickas till servern som include.
const CONTENTS = [
  ['data', 'Speldata'],
  ['players', 'Spelarna'],
  ['ai', 'AI-analys'],
]

// Visar och sparar efterhandsanalysen som bilder. Alla format har samma bilder.
// hasAnalysis är sant när minst en del av AI-analysen är godkänd.
function DeckPanel({ report, hasAnalysis }) {
  const { scenario } = report
  const [chosen, setChosen] = useState(['data'])
  const available = {
    data: true,
    players: scenario.goals_revealed && report.reflections.some(({ excluded }) => !excluded),
    ai: hasAnalysis,
  }
  const include = CONTENTS.map(([key]) => key)
    .filter((key) => available[key] && chosen.includes(key))
    .join(',')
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
            className={`mr-6 inline-flex items-center gap-2 ${available[key] ? '' : 'text-muted'}`}
          >
            <input
              type="checkbox"
              checked={available[key] && chosen.includes(key)}
              disabled={!available[key]}
              onChange={() =>
                setChosen(
                  chosen.includes(key) ? chosen.filter((other) => other !== key) : [...chosen, key],
                )
              }
              className="size-4 accent-accent"
            />
            {name}
          </label>
        ))}
        {!available.players && (
          <p className="mt-1 text-sm text-muted">
            Spelarna går att välja när svaren är låsta och minst ett är med.
          </p>
        )}
        {!hasAnalysis && (
          <p className="mt-1 text-sm text-muted">
            AI-analysen går att välja när minst en del av den är godkänd.
          </p>
        )}
        {!include && (
          <p role="status" className="mt-1 text-sm text-accent">
            Välj minst en källa.
          </p>
        )}
      </fieldset>
      <div className="flex flex-wrap items-center gap-3">
        <Button type="button" disabled={!include} onClick={present}>
          Presentera
        </Button>
        <Button
          secondary
          type="button"
          disabled={busy || !include}
          onClick={() => run(async () => setPrinting(await getDeck(scenario.id, include)))}
        >
          Spara som PDF
        </Button>
        <Button secondary type="button" disabled={busy || !include} onClick={() => download('pptx')}>
          Ladda ner PowerPoint
        </Button>
        <Button secondary type="button" disabled={busy || !include} onClick={() => download('md')}>
          Ladda ner Markdown
        </Button>
      </div>
      <div className="space-y-1 text-sm text-muted">
        <p>
          Alla format har samma bilder, och varje bild visar sin källa. Argumenten står i anteckningarna i PowerPoint och Markdown.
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
