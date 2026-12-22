import { useId, useState } from 'react'
import { isAiOff, isBudgetSpent, useAi } from '../aiContext.js'
import { getNarrativeDraft } from '../api.js'
import AiPrice from './AiPrice.jsx'
import Button from './Button.jsx'
import MainAction from './MainAction.jsx'
import TextField from './TextField.jsx'

// Berättelsen om vad som hände. Den kan skrivas och ändras även efter avgörandet.
// Utan onSave går den bara att läsa.
function Narrative({ actionId, narrative, onSave }) {
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(narrative)
  const [saving, setSaving] = useState(false)
  const [drafting, setDrafting] = useState(false)
  const [error, setError] = useState(null)
  const [paid, setPaid] = useState(null) // vad det senaste utkastet kostade, i kronor
  const formId = useId()
  const { status, refresh } = useAi()
  const usesAi = !isAiOff(status)

  // Utkastet hamnar i textrutan. Spelledaren läser, ändrar och sparar själv.
  async function handleDraft() {
    setDrafting(true)
    setError(null)
    try {
      const draft = await getNarrativeDraft(actionId)
      setText((current) => current || draft.narrative) // skriv inte över det som redan står
      setPaid(draft.cost)
    } catch (err) {
      setError(err.message)
    }
    setDrafting(false)
    refresh() // även ett misslyckat svar kan ha kostat något
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const saved = await onSave(text)
    setSaving(false)
    if (saved) setEditing(false)
  }

  if (!onSave) {
    return <p className="whitespace-pre-line">{narrative || 'Berättelse saknas.'}</p>
  }

  if (narrative && !editing) {
    return (
      <div className="space-y-2">
        <p className="whitespace-pre-line">{narrative}</p>
        <Button
          secondary
          type="button"
          onClick={() => {
            setText(narrative) // agy: läs alltid in senaste sparade texten
            setError(null)
            setEditing(true)
          }}
        >
          Ändra berättelse
        </Button>
      </div>
    )
  }

  return (
    <form id={formId} onSubmit={handleSubmit} className="space-y-2">
      <TextField
        label="Vad hände?"
        value={text}
        onChange={setText}
        placeholder="1–3 meningar"
        multiline
        required
      />
      {text === '' && usesAi && (
        <div className="space-y-2">
          <Button secondary type="button" disabled={drafting || isBudgetSpent(status)} onClick={handleDraft}>
            {drafting ? 'AI:n skriver' : 'Föreslå text med AI'}
          </Button>
          <AiPrice kind="narrative" paid={paid} />
          <p className="text-sm text-muted">
            Spelledaren skriver vad som hände, eller ändrar AI:ns utkast.
          </p>
        </div>
      )}
      {text !== '' && paid !== null && <AiPrice kind="narrative" paid={paid} />}
      {error && <p className="text-sm text-red-400">{error}</p>}
      <div className="flex items-center gap-3">
        <MainAction
          form={formId}
          disabled={saving}
          status="Berätta vad som hände."
          hint="Texten visas på projektorn och i efterhandsanalysen."
        >
          Spara berättelse
        </MainAction>
        {/* agy: gör det möjligt att avbryta redigering av en befintlig berättelse */}
        {narrative && (
          <Button
            secondary
            type="button"
            onClick={() => {
              setText(narrative)
              setError(null)
              setEditing(false)
            }}
          >
            Avbryt
          </Button>
        )}
      </div>
    </form>
  )
}

export default Narrative
