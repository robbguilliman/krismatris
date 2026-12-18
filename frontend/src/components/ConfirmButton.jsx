import { useState } from 'react'

const LOOK = 'text-sm underline underline-offset-4 hover:text-accent'

// En diskret knapp för något som inte går att ångra. Den kräver ett andra klick.
// note är en valfri upplysning som visas före det andra klicket.
function ConfirmButton({ label, confirmLabel, note, onConfirm }) {
  const [asking, setAsking] = useState(false)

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
