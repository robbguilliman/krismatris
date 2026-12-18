import { useState } from 'react'

const LOOK = 'text-sm underline underline-offset-4 hover:text-accent'

// En diskret knapp för något som inte går att ångra. Den kräver ett andra klick.
function ConfirmButton({ label, confirmLabel, onConfirm }) {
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
    <span className="inline-flex gap-3">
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
