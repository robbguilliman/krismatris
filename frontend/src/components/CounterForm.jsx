import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// En spelares eget motargument. onSave(text) ger true om det gick bra.
function CounterForm({ onSave }) {
  const [draft, setDraft] = useState(null) // null = formuläret är stängt
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const saved = await onSave(draft.trim())
    setSaving(false)
    if (saved) setDraft(null)
  }

  if (draft === null) {
    return (
      <Button secondary type="button" onClick={() => setDraft('')}>
        Skriv motargument
      </Button>
    )
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <TextField
        label="Vad talar emot? (högst 200 tecken)"
        value={draft}
        onChange={setDraft}
        maxLength={200}
        multiline
        required
      />
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={saving || !draft.trim()}>Skicka motargument</Button>
        <Button secondary type="button" onClick={() => setDraft(null)}>
          Avbryt
        </Button>
      </div>
    </form>
  )
}

export default CounterForm
