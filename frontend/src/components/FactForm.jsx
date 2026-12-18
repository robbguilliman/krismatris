import { useState } from 'react'
import Button from './Button.jsx'

const MAX_TEXT = 120 // samma gräns som i backend

// En rad text som blir ett faktum. initialText är ett förslag som går att skriva om. onAdd(text) returnerar true om det sparades.
function FactForm({ label, initialText = '', autoFocus = false, onAdd }) {
  const [text, setText] = useState(initialText)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    if (await onAdd(text)) setText('')
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <label className="block">
        <span className="text-sm text-muted">{label}</span>
        <input
          autoFocus={autoFocus}
          required
          maxLength={MAX_TEXT}
          placeholder="Till exempel: Hamnen har ström"
          value={text}
          onChange={(event) => setText(event.target.value)}
          className="mt-1 block w-full border border-line bg-night px-3 py-2"
        />
      </label>
      <Button secondary disabled={saving}>
        Spara faktum
      </Button>
    </form>
  )
}

export default FactForm
