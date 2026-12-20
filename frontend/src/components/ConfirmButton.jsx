import { useState } from 'react'
import Button from './Button.jsx'

const LOOK = 'text-sm underline underline-offset-4 hover:text-accent'

// En diskret knapp för något som inte går att ångra. Den kräver ett andra klick.
// note är en valfri upplysning som visas före det andra klicket. asButton ger en vanlig knapp, för ett
// steg som ska synas.
function ConfirmButton({ label, confirmLabel, note, onConfirm, asButton = false }) {
  const [asking, setAsking] = useState(false)

  if (!asking && asButton) {
    return (
      <Button type="button" onClick={() => setAsking(true)}>
        {label}
      </Button>
    )
  }
  if (!asking) {
    return (
      <button type="button" className={`${LOOK} text-muted`} onClick={() => setAsking(true)}>
        {label}
      </button>
    )
  }

  async function handleConfirm() {
    await onConfirm()
    setAsking(false)
  }

  return (
    <span className="inline-flex flex-wrap gap-x-3">
      {note && <span className="w-full text-sm">{note}</span>}
      <button type="button" className={`${LOOK} font-bold text-accent`} onClick={handleConfirm}>
        {confirmLabel}
      </button>
      <button type="button" className={`${LOOK} text-muted`} onClick={() => setAsking(false)}>
        Avbryt
      </button>
    </span>
  )
}

export default ConfirmButton
