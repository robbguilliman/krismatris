import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Berättelsen om vad som hände. Den kan skrivas och ändras även efter avgörandet.
// Utan onSave går den bara att läsa.
function Narrative({ narrative, onSave }) {
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(narrative)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const saved = await onSave(text)
    setSaving(false)
    if (saved) setEditing(false)
  }

  if (!onSave) {
    return <p className="text-sm whitespace-pre-line">{narrative || 'Berättelse saknas.'}</p>
  }

  if (narrative && !editing) {
    return (
      <div className="space-y-2">
        <p className="text-sm whitespace-pre-line">{narrative}</p>
        <Button secondary onClick={() => setEditing(true)}>
          Ändra berättelse
        </Button>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <TextField label="Vad hände?" value={text} onChange={setText} multiline required />
      <Button disabled={saving}>Spara berättelse</Button>
    </form>
  )
}

export default Narrative
