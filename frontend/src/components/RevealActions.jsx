import { useState } from 'react'
import Button from './Button.jsx'

// Spelledaren bestämmer när alla får se dragets handlingar. Det går inte att ångra, så
// knappen kräver ett andra klick. count är antalet aktörer som har lämnat in. Saknas någon
// frågar OverrideDialog i stället om spelledaren vill avslöja ändå.
function RevealActions({ count, total, onReveal }) {
  const [asking, setAsking] = useState(false)
  const [saving, setSaving] = useState(false)
  const ready = count === total

  async function handleReveal() {
    setSaving(true)
    await onReveal()
    setSaving(false)
    setAsking(false)
  }

  return (
    <div className="panel mb-4 flex flex-wrap items-center gap-x-6 gap-y-3 p-4">
      {asking && ready ? (
        <>
          <Button type="button" disabled={saving} onClick={handleReveal}>
            Ja, visa för alla
          </Button>
          <Button secondary type="button" onClick={() => setAsking(false)}>
            Avbryt
          </Button>
        </>
      ) : (
        <Button
          type="button"
          blocked={!ready}
          onClick={ready ? () => setAsking(true) : onReveal}
        >
          Avslöja handlingar
        </Button>
      )}
      <div className="min-w-0">
        <p className="font-mono" aria-live="polite">
          {count} av {total} har lämnat in
        </p>
        <p className="text-sm text-muted">
          {ready
            ? 'Efter avslöjandet kan spelarna inte ändra sina handlingar.'
            : 'Handlingarna är dolda för de andra tills du avslöjar dem.'}
        </p>
      </div>
    </div>
  )
}

export default RevealActions
