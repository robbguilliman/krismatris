import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import KindPicker from './KindPicker.jsx'
import TextField from './TextField.jsx'
import { MAX_INSIGHT } from './insightKinds.js'

// Databasen sparar tiden i UTC. Den visas i datorns egen tid, till exempel "20 dec. 14:32".
const showTime = (createdAt) =>
  new Date(`${createdAt.replace(' ', 'T')}Z`).toLocaleString('sv-SE', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })

// En anteckning eller insikt i listan, som går att ändra och ta bort. heading är raden ovanför texten.
// En insikt har kind, och då går typen också att ändra.
// onSave({ text, kind }) returnerar true om ändringen sparades.
function NoteItem({ note, heading, onSave, onDelete }) {
  const [draft, setDraft] = useState(null) // null = visas bara
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    if (await onSave(draft)) setDraft(null)
    setSaving(false)
  }

  return (
    <li className="panel space-y-2 p-4">
      <p className="font-mono text-sm text-accent">
        {heading} · {showTime(note.created_at)}
      </p>
      {draft ? (
        <form onSubmit={handleSubmit} className="space-y-3">
          {note.kind && (
            <KindPicker value={draft.kind} onPick={(kind) => setDraft({ ...draft, kind })} />
          )}
          <TextField
            label="Ändra texten"
            value={draft.text}
            onChange={(text) => setDraft({ ...draft, text })}
            maxLength={note.kind ? MAX_INSIGHT : undefined}
            rows={note.kind ? 2 : 5}
            multiline
            required
          />
          <div className="flex flex-wrap gap-3">
            <Button disabled={saving}>Spara ändring</Button>
            <Button secondary type="button" onClick={() => setDraft(null)}>
              Avbryt
            </Button>
          </div>
        </form>
      ) : (
        <>
          <p className="whitespace-pre-line wrap-anywhere">{note.text}</p>
          <div className="flex flex-wrap items-center gap-4">
            <Button
              secondary
              type="button"
              onClick={() => setDraft({ text: note.text, kind: note.kind })}
            >
              Ändra
            </Button>
            <ConfirmButton label="Ta bort" confirmLabel="Ja, ta bort" onConfirm={onDelete} />
          </div>
        </>
      )}
    </li>
  )
}

export default NoteItem
