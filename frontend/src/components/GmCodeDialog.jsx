import { useEffect, useRef, useState } from 'react'
import { getMe } from '../api.js'
import Button from './Button.jsx'

// Visas när servern svarar att spelledarkoden saknas eller är fel.
// onDone(kod) när servern har godkänt koden, onDone(null) om någon avbryter.
function GmCodeDialog({ onDone }) {
  const [code, setCode] = useState('')
  const [error, setError] = useState(null)
  const [checking, setChecking] = useState(false)
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    dialog.showModal() // resten av sidan går inte att använda så länge rutan är öppen
    return () => dialog.close()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setChecking(true)
    setError(null)
    try {
      const me = await getMe(code.trim())
      if (me.role === 'gm') return onDone(code.trim())
      setError('Det är inte spelledarkoden')
    } catch (err) {
      setError(err.message)
    }
    setChecking(false)
  }

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="gm-code-title"
      onCancel={(event) => {
        event.preventDefault() // Escape: React tar bort rutan, inte webbläsaren
        onDone(null)
      }}
      className="m-auto w-[min(28rem,90vw)] border border-accent bg-panel p-6 text-ink backdrop:bg-black/70"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <h2 id="gm-code-title" className="font-mono text-xl font-bold">
          Ange spelledarkod
        </h2>
        <p className="text-sm text-muted">
          Koden står efter GM_CODE i backend/.env. Saknas den där visas en kod i terminalen där
          backend startades.
        </p>
        <label className="block">
          <span className="text-sm text-muted">Spelledarkod</span>
          <input
            type="password"
            autoComplete="off"
            autoFocus
            required
            value={code}
            onChange={(event) => setCode(event.target.value)}
            className="mt-1 block w-full border border-line bg-night px-3 py-2"
          />
        </label>
        {error && <p className="text-red-400">{error}</p>}
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={checking}>Fortsätt</Button>
          <Button secondary type="button" onClick={() => onDone(null)}>
            Avbryt
          </Button>
        </div>
      </form>
    </dialog>
  )
}

export default GmCodeDialog
