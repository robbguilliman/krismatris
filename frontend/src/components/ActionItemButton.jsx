import { useState } from 'react'
import ActionItemForm from './ActionItemForm.jsx'

// "Gör till åtgärd" vid en lärdom. saved är antalet åtgärder som redan bygger på den.
function ActionItemButton({ saved, onSave }) {
  const [open, setOpen] = useState(false)

  if (open) return <ActionItemForm onSave={onSave} onClose={() => setOpen(false)} />
  return (
    <span className="inline-flex flex-wrap items-center gap-x-3">
      <button
        type="button"
        className="text-sm text-accent underline underline-offset-4"
        onClick={() => setOpen(true)}
      >
        Gör till åtgärd
      </button>
      {saved > 0 && (
        <span className="text-sm text-green-400">
          <span aria-hidden="true">✓</span> {saved === 1 ? 'Finns som åtgärd' : `${saved} åtgärder`}
        </span>
      )}
    </span>
  )
}

export default ActionItemButton
