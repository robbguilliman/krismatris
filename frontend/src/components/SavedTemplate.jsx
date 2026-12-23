import { useState } from 'react'
import { startTemplate } from '../api.js'
import Button from './Button.jsx'

// Visas när ett nytt scenario är sparat som mall, eller när en redigerad mall är sparad (changed).
function SavedTemplate({ template, changed = false }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function start() {
    setBusy(true)
    setError(null)
    try {
      const game = await startTemplate(template.key)
      window.location.replace(`#/scenarios/${game.id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div role="status" className="space-y-4">
      {changed ? (
        <p>
          Ändringarna i mallen <strong>{template.title}</strong> är sparade. Nya omgångar får dem.
          Omgångar som redan är startade ändras inte.
        </p>
      ) : (
        <p>
          Mallen <strong>{template.title}</strong> är sparad. Den finns på startsidan och går att
          spela flera gånger.
        </p>
      )}
      {error && <p className="text-red-400">{error}</p>}
      <div className="flex flex-wrap gap-3">
        <Button type="button" disabled={busy} onClick={start}>
          Starta spelet
        </Button>
        <Button
          secondary
          type="button"
          onClick={() => {
            window.location.hash = '#/'
          }}
        >
          Till startsidan
        </Button>
      </div>
    </div>
  )
}

export default SavedTemplate
