import { useState } from 'react'
import { updateAnalysis } from '../api.js'
import ActionItemButton from './ActionItemButton.jsx'
import Button from './Button.jsx'
import Feature from './Feature.jsx'
import TextField from './TextField.jsx'

const LINK = 'text-sm text-accent underline underline-offset-4 disabled:text-muted'

// Läget i ord och tecken, så att färgen inte är den enda skillnaden.
const STATES = {
  utkast: { text: 'Utkast, inte granskat', mark: '?', look: 'border-dashed border-muted text-muted' },
  godkänd: { text: 'Godkänd', mark: '✓', look: 'border-green-400 text-green-400' },
  struken: { text: 'Struken', mark: '×', look: 'border-red-400 text-red-400' },
}

// En del av AI-analysen. onChanged hämtar delarna på nytt efter en ändring. items är åtgärderna och
// onAddItem sparar en ny, som bygger på en godkänd lärdom.
function AnalysisPart({ part, items, onChanged, onAddItem }) {
  const [draft, setDraft] = useState(null) // texten som ändras, null = ändrar inte
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const state = STATES[part.status]
  const isStruck = part.status === 'struken'

  async function save(change) {
    setBusy(true)
    setError(null)
    try {
      await updateAnalysis(part.id, change)
      setDraft(null)
      await onChanged()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <li className="space-y-3 border border-line bg-night/40 p-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <h3 className="font-mono font-bold">{part.title}</h3>
        <span className={`border px-2 py-0.5 font-mono text-sm ${state.look}`}>
          <span aria-hidden="true">{state.mark}</span> {state.text}
        </span>
        {part.edited && <span className="text-sm text-muted">Redigerad av spelledaren</span>}
      </div>
      {part.removed > 0 && (
        <p className="text-sm text-muted">
          {part.removed === 1 ? '1 påstående' : `${part.removed} påståenden`} togs bort, för att hänvisningen saknades eller gällde ett drag som
          inte finns.
        </p>
      )}

      {draft === null && (
        <>
          {!isStruck && (
            <PartText text={part.text}>
              {part.part === 'lärdomar' &&
                part.status === 'godkänd' &&
                ((lesson) => (
                  <Feature name="action_items">
                    <div className="pb-2 pl-5">
                      <ActionItemButton
                        saved={items.filter((item) => item.from_ai && item.lesson === lesson).length}
                        onSave={(fields) => onAddItem({ ...fields, analysis_id: part.id, lesson })}
                      />
                    </div>
                  </Feature>
                ))}
            </PartText>
          )}
          <div className="flex flex-wrap items-center gap-4">
            {part.status === 'utkast' && (
              <Button
                secondary
                type="button"
                disabled={busy}
                onClick={() => save({ status: 'godkänd' })}
              >
                Godkänn
              </Button>
            )}
            {!isStruck && (
              <button
                type="button"
                className={LINK}
                disabled={busy}
                onClick={() => setDraft(part.text)}
              >
                Ändra
              </button>
            )}
            <button
              type="button"
              className={LINK}
              disabled={busy}
              onClick={() => save({ status: part.status === 'utkast' ? 'struken' : 'utkast' })}
            >
              {{ utkast: 'Stryk', godkänd: 'Ta tillbaka godkännandet', struken: 'Ta tillbaka' }[part.status]}
            </button>
          </div>
        </>
      )}
      {draft !== null && (
        <form
          className="space-y-3"
          onSubmit={(event) => {
            event.preventDefault()
            save({ text: draft })
          }}
        >
          <TextField label={`Text om ${part.title}`} value={draft} onChange={setDraft} multiline rows={12} />
          <p className="text-sm text-muted">
            En rad som börjar med streck är ett påstående, de andra är rubriker. Skriv draget inom
            parentes. Delen måste godkännas igen när den är ändrad.
          </p>
          <div className="flex flex-wrap items-center gap-4">
            <Button disabled={busy || !draft.trim() || draft.trim() === part.text}>Spara ändringen</Button>
            <button type="button" className={LINK} onClick={() => setDraft(null)}>
              Avbryt
            </button>
          </div>
        </form>
      )}
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </li>
  )
}

// Texten med rubriker och punkter. Servern läser samma format i read_claims (deck.py). children är en
// valfri funktion som får en punkt och ger det som ska stå under den.
function PartText({ text, children }) {
  const lines = text.split('\n').filter((line) => line.trim())
  return (
    <div className="space-y-1">
      {lines.map((line, index) =>
        line.startsWith('- ') ? (
          <div key={index}>
            <p className="pl-5 -indent-4 wrap-anywhere">•&ensp;{line.slice(2)}</p>
            {children && children(line.slice(2).trim())}
          </div>
        ) : (
          <h4 key={index} className="pt-2 font-mono text-sm font-bold text-accent">
            {line}
          </h4>
        ),
      )}
    </div>
  )
}

export default AnalysisPart
