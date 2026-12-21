import { useState } from 'react'
import Button from './Button.jsx'

// agy: Valfri tidsetikett för det aktuella draget och grundtidsram i Steg 1 (Läget).
// Lämnas fältet tomt syns inget extra i sidhuvudet, på projektorn eller i efterhandsanalysen.
function TurnTimeEditor({ scenario, onSave }) {
  const currentLabel = scenario.turn_labels?.[String(scenario.current_turn)] ?? ''
  const [label, setLabel] = useState(currentLabel)
  const [saving, setSaving] = useState(false)

  const dirty = label.trim() !== currentLabel

  async function handleSubmit(event) {
    event.preventDefault()
    setSaving(true)
    await onSave({ turn_label: label.trim() })
    setSaving(false)
  }

  async function handleClear() {
    setSaving(true)
    setLabel('')
    await onSave({ turn_label: '' })
    setSaving(false)
  }

  return (
    <section className="panel space-y-2 px-5 py-4" aria-label="Tid i krisen">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-mono text-sm font-bold tracking-wider text-accent uppercase">
          Tid i krisen (valfritt)
        </h3>
        {scenario.time_scale && (
          <p className="text-sm text-muted">
            <strong className="font-mono text-ink">Tidsram:</strong> {scenario.time_scale}
          </p>
        )}
      </div>
      <form onSubmit={handleSubmit} className="flex flex-wrap items-end gap-2">
        <label className="min-w-52 flex-1 text-sm text-muted">
          Tidsetikett för drag {scenario.current_turn}
          <input
            type="text"
            maxLength={60}
            value={label}
            onChange={(event) => setLabel(event.target.value)}
            placeholder="Till exempel: Dag 1, kl. 18–22 eller Vecka 2"
            className="mt-1 block w-full border border-line bg-night px-3 py-1.5 font-mono text-sm text-ink"
          />
        </label>
        <Button secondary type="submit" disabled={saving || !dirty}>
          Spara tid
        </Button>
        {currentLabel && (
          <Button secondary type="button" disabled={saving} onClick={handleClear}>
            Rensa
          </Button>
        )}
      </form>
      <p className="text-xs text-muted">
        Syns bredvid DRAG {scenario.current_turn} på projektorn, hos spelarna och i
        efterhandsanalysen. Lämna tomt om draget inte behöver en tidsangivelse.
      </p>
    </section>
  )
}

export default TurnTimeEditor
