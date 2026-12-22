import { useRef, useState } from 'react'
import { restoreRunBackup } from '../api.js'
import Button from './Button.jsx'

// Läser in en sparad säkerhetskopia av en omgång (.json) som en ny omgång med färska länkar.
function RestoreBackup({ onRestored }) {
  const inputRef = useRef(null)
  const [busy, setBusy] = useState(false)
  const [restored, setRestored] = useState(null)
  const [error, setError] = useState(null)

  async function handleFile(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setBusy(true)
    setError(null)
    setRestored(null)
    try {
      const scenario = await restoreRunBackup(file)
      setRestored(scenario)
      await onRestored(scenario)
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <section className="panel space-y-3 p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h2 className="font-mono text-sm font-bold tracking-widest text-accent uppercase">
            Säkerhetskopia av omgång
          </h2>
          <p className="text-sm text-muted">
            Återställ en tidigare säkerhetskopierad omgång (.json) med alla drag, karta, slutsatser
            och åtgärder. Den läggs till som en ny omgång med färska spelarlänkar.
          </p>
        </div>
        <div>
          <input
            ref={inputRef}
            type="file"
            accept=".json,application/json"
            onChange={handleFile}
            className="hidden"
            aria-label="Välj säkerhetskopia av omgång"
          />
          <Button
            secondary
            type="button"
            disabled={busy}
            onClick={() => inputRef.current?.click()}
          >
            {busy ? 'Återställer...' : 'Återställ säkerhetskopia'}
          </Button>
        </div>
      </div>
      {restored && (
        <p role="status" className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-green-400">
          <span>Omgången &ldquo;{restored.title}&rdquo; är återställd.</span>
          <a href={`#/scenarios/${restored.id}`} className="text-accent underline underline-offset-4">
            Öppna spelet
          </a>
          <a
            href={`#/scenarios/${restored.id}/report`}
            className="text-accent underline underline-offset-4"
          >
            Efterhandsanalys
          </a>
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </section>
  )
}

export default RestoreBackup
