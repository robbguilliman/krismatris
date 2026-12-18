import { useState } from 'react'
import { getNarrativeDraft } from '../api.js'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Berättelsen om vad som hände. Den kan skrivas och ändras även efter avgörandet.
// Utan onSave går den bara att läsa.
function Narrative({ actionId, narrative, onSave }) {
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(narrative)
  const [saving, setSaving] = useState(false)
  const [drafting, setDrafting] = useState(false)
  const [error, setError] = useState(null)

  // Utkastet hamnar i textrutan. Spelledaren läser, ändrar och sparar själv.
  async function handleDraft() {
    setDrafting(true)
    setError(null)
    try {
      const draft = await getNarrativeDraft(actionId)
      setText((current) => current || draft.narrative) // skriv inte över det som redan står
    } catch (err) {
      setError(err.message)
    }
    setDrafting(false)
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
        <Button secondary onClick={() => setEditing(true)}>
          Ändra berättelse
        </Button>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <TextField label="Vad hände?" value={text} onChange={setText} multiline required />
      {text === '' && (
        <div className="space-y-2">
          <Button secondary type="button" disabled={drafting} onClick={handleDraft}>
            {drafting ? 'AI:n skriver' : 'Föreslå text med AI'}
          </Button>
          <p className="text-sm text-muted">
            Spelledaren skriver vad som hände, eller ändrar AI:ns utkast.
          </p>
        </div>
      )}
      {error && <p className="text-sm text-red-400">{error}</p>}
      <Button disabled={saving}>Spara berättelse</Button>
    </form>
  )
}

export default Narrative
