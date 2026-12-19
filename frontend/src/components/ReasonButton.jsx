import { useState } from 'react'
import Button from './Button.jsx'
import ReasonField from './ReasonField.jsx'

// En knapp för ett ingrepp som alltid kräver en motivering. note förklarar vad som händer.
// initialReason är ett förslag på motivering. onConfirm(motivering) ger true om det sparades.
function ReasonButton({ label, confirmLabel = label, note, initialReason = '', onConfirm }) {
  const [open, setOpen] = useState(false)
  const [reason, setReason] = useState(initialReason)
  const [saving, setSaving] = useState(false)

  if (!open) {
    return (
      <Button secondary type="button" onClick={() => setOpen(true)}>
        {label}
      </Button>
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (!reason.trim()) return
    setSaving(true)
    if (await onConfirm(reason)) {
      setOpen(false)
      setReason(initialReason)
    }
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2 border border-line p-3">
      <p className="text-sm">{note}</p>
      <ReasonField value={reason} onChange={setReason} autoFocus />
      <div className="flex flex-wrap gap-3">
        <Button disabled={saving}>{confirmLabel}</Button>
        <Button secondary type="button" onClick={() => setOpen(false)}>
          Avbryt
        </Button>
      </div>
    </form>
  )
}

export default ReasonButton
