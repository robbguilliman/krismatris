import { useEffect, useRef } from 'react'
import Button from './Button.jsx'

// Visar kartan i full storlek ovanpå sidan, så att spelaren kan granska zoner och markörer
// utan att tappa halvskriven text. Escape eller ett klick utanför stänger.
function MapModal({ open, title = 'Karta', onClose, children }) {
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      aria-label={title}
      onClose={onClose}
      onClick={(event) => event.target === dialogRef.current && onClose()}
      className="m-auto max-h-[94dvh] w-[min(74rem,96vw)] max-w-none overflow-y-auto border border-accent bg-night text-ink backdrop:bg-black/80"
    >
      <div className="space-y-4 p-5 max-sm:p-3">
        <div className="flex items-center justify-between gap-3">
          <h2 className="flex flex-1 items-center gap-3 font-mono text-lg font-bold tracking-widest uppercase">
            <span className="h-5 w-1.5 bg-accent" />
            {title}
            <span className="h-px flex-1 bg-line" />
          </h2>
          <Button secondary type="button" onClick={onClose}>
            Stäng
          </Button>
        </div>
        {open && children}
      </div>
    </dialog>
  )
}

export default MapModal
