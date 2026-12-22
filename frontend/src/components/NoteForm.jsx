import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Fältet för en ny anteckning. Det töms när anteckningen är sparad och syns i listan under.
// onAdd(text) returnerar true om den sparades.
function NoteForm({ onAdd }) {
  const [text, setText] = useState('')
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    if (await onAdd(text)) setText('')
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <TextField
        label="Ny anteckning"
        value={text}
        onChange={setText}
        placeholder="Kort minnesstöd"
        multiline
        required
      />
      <Button disabled={saving}>Spara anteckning</Button>
    </form>
  )
}

export default NoteForm
