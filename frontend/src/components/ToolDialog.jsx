import { useEffect, useRef } from 'react'
import Button from './Button.jsx'

// En ruta från högerkanten, för det som inte behövs hela tiden. Innehållet finns kvar när rutan är
// stängd, så att halvskriven text inte försvinner. Escape eller ett klick utanför stänger.
// error är det senaste felet. Det visas här också, eftersom rutan ligger över sidan.
function ToolDialog({ label, open, error, onClose, children }) {
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      aria-label={label}
      onClose={onClose}
      onClick={(event) => event.target === dialogRef.current && onClose()}
      className="mr-0 ml-auto h-dvh max-h-none w-[min(46rem,100vw)] max-w-none border-l border-accent bg-night text-ink backdrop:bg-black/70"
    >
      <div className="min-h-full space-y-5 p-6 max-sm:p-4">
        <div className="flex justify-end">
          <Button secondary type="button" onClick={onClose}>
            Stäng
          </Button>
        </div>
        {open && error && (
          <p role="alert" className="border border-red-400 bg-panel p-3 text-red-400">
            {error}
          </p>
        )}
        {children}
      </div>
    </dialog>
  )
}

export default ToolDialog
