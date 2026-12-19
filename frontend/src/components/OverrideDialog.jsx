import { useEffect, useRef, useState } from 'react'
import Button from './Button.jsx'
import ReasonField from './ReasonField.jsx'

// Visas när en regel säger nej till spelledaren. message är serverns förklaring.
// onDone(motivering) för att göra det ändå, onDone(null) för att låta bli.
function OverrideDialog({ message, onDone }) {
  const [reason, setReason] = useState('')
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    dialog.showModal() // resten av sidan går inte att använda så länge rutan är öppen
    return () => dialog.close()
  }, [])

  function handleSubmit(event) {
    event.preventDefault()
    if (reason.trim()) onDone(reason.trim())
  }

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="override-title"
      onCancel={(event) => {
        event.preventDefault() // Escape: React tar bort rutan, inte webbläsaren
        onDone(null)
      }}
      className="m-auto w-[min(32rem,90vw)] border border-accent bg-panel p-6 text-ink backdrop:bg-black/70"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <h2 id="override-title" className="font-mono text-xl font-bold">
          En regel säger nej
        </h2>
        <p className="wrap-anywhere">{message}.</p>
        <p className="text-sm text-muted">Du som spelledare får göra det ändå.</p>
        <ReasonField value={reason} onChange={setReason} autoFocus />
        <div className="flex flex-wrap items-center gap-3">
          <Button>Gör ändå</Button>
          <Button secondary type="button" onClick={() => onDone(null)}>
            Avbryt
          </Button>
        </div>
      </form>
    </dialog>
  )
}

export default OverrideDialog
