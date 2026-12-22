import { useCallback, useEffect, useState } from 'react'
import { getDeck, getDeckFile } from '../api.js'
import Button from './Button.jsx'
import MethodNote from './MethodNote.jsx'
import PrintDeck from './PrintDeck.jsx'
import {
  openPresentationChannel,
  PRESENTATION_RETURN_KEY,
} from './presentationChannel.js'
import { fileName, saveFile } from './saveFile.js'

// Källorna som går att ta med, i den ordning de visas. Nycklarna skickas till servern som include.
const CONTENTS = [
  ['data', 'Speldata'],
  ['players', 'Spelarna'],
  ['ai', 'AI-analys'],
]

// Visar och sparar efterhandsanalysen som bilder. Alla format har samma bilder.
// hasAnalysis är sant när minst en del av AI-analysen är godkänd.
function DeckPanel({ report, hasAnalysis, hasUnsavedConclusions = false }) {
  const { scenario } = report
  // Alla tillgängliga källor är ikryssade som standard; bara det spelledaren bockar av utesluts.
  const [unchecked, setUnchecked] = useState([])
  const [projectorReady, setProjectorReady] = useState(false)
  const [sentToProjector, setSentToProjector] = useState(false)
  const available = {
    data: true,
    players: scenario.goals_revealed && report.reflections.some(({ excluded }) => !excluded),
    ai: hasAnalysis,
  }
  const isChecked = (key) => available[key] && !unchecked.includes(key)
  const include = CONTENTS.map(([key]) => key).filter(isChecked).join(',')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [printing, setPrinting] = useState(null) // leken som skrivs ut
  const [noteOpen, setNoteOpen] = useState(false)
  const hasInsights = report.turns.some(({ insights }) => insights.length > 0)

  // Upptäck om projektorfönstret är öppet i samma webbläsare så Presentera kan visa bilderna där.
  useEffect(() => {
    const channel = openPresentationChannel()
    if (!channel) return undefined
    channel.onmessage = (event) => {
      const msg = event.data
      if (!msg || String(msg.scenarioId) !== String(scenario.id)) return
      if (msg.type === 'pong' || msg.type === 'ack') setProjectorReady(true)
      if (msg.type === 'ack') setSentToProjector(true)
      if (msg.type === 'bye') {
        setProjectorReady(false)
        setSentToProjector(false)
      }
    }
    channel.postMessage({ type: 'ping', scenarioId: scenario.id })
    return () => channel.close()
  }, [scenario.id])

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
  function presentHere() {
    sessionStorage.removeItem(PRESENTATION_RETURN_KEY)
    document.documentElement.requestFullscreen?.().catch(() => {})
    window.location.hash = `#/scenarios/${scenario.id}/presentation/${include}`
  }

  function present() {
    if (!projectorReady) {
      presentHere()
      return
    }
    const channel = openPresentationChannel()
    if (!channel) {
      presentHere()
      return
    }
    let acknowledged = false
    channel.onmessage = (event) => {
      if (event.data?.type === 'ack' && String(event.data.scenarioId) === String(scenario.id)) {
        acknowledged = true
        setSentToProjector(true)
        channel.close()
      }
    }
    channel.postMessage({ type: 'present', scenarioId: scenario.id, include })
    setTimeout(() => {
      if (acknowledged) return
      channel.close()
      setProjectorReady(false)
      presentHere()
    }, 180)
  }

  const download = (ending) =>
    run(async () => {
      const file = await getDeckFile(scenario.id, ending, include)
      saveFile(fileName(`${scenario.title} analys`, ending), file, file.type)
    })

  const closePrint = useCallback(() => setPrinting(null), [setPrinting])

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
              checked={isChecked(key)}
              disabled={!available[key]}
              onChange={() =>
                setUnchecked((old) =>
                  old.includes(key) ? old.filter((other) => other !== key) : [...old, key],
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
      {hasUnsavedConclusions && (
        <p role="alert" className="border border-amber-400/70 bg-amber-500/10 px-3 py-2 text-sm text-amber-200">
          Du har osparade slutsatser. Klicka på <strong>Spara slutsatser</strong> ovan innan du
          presenterar eller exporterar om de ska komma med.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button type="button" disabled={!include} onClick={present}>
          {projectorReady ? 'Presentera på projektorn' : 'Presentera'}
        </Button>
        {projectorReady && (
          <Button secondary type="button" disabled={!include} onClick={presentHere}>
            Visa här i stället
          </Button>
        )}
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
      {sentToProjector && (
        <p role="status" className="text-sm text-emerald-300">
          Bilderna visas nu i projektorfönstret. Ändrar du källorna ovan, klicka på Presentera på
          projektorn igen för att uppdatera.
        </p>
      )}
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
