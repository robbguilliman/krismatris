import { useState } from 'react'
import Button from './Button.jsx'

const DELTAS = [-2, -1, 1, 2]
const MAX_REASON = 120 // samma gräns som i backend

// Välj ett steg på en indikator och skriv varför. onSave(indicatorId, { delta, reason })
// returnerar true om ändringen sparades.
function IndicatorChangeForm({ indicators, onSave }) {
  const [choice, setChoice] = useState(null) // { id, delta }
  const [reason, setReason] = useState('')
  const [saving, setSaving] = useState(false)

  // Värdet kan ha ändrats sedan valet gjordes, till exempel på ett annat kort.
  const fits = (indicator, delta) =>
    indicator.value + delta >= indicator.min_value && indicator.value + delta <= indicator.max_value
  const valid =
    choice && fits(indicators.find((indicator) => indicator.id === choice.id), choice.delta)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving || !valid) return
    setSaving(true)
    if (await onSave(choice.id, { delta: choice.delta, reason })) {
      setChoice(null)
      setReason('')
    }
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      {indicators.map((indicator) => (
        <div
          key={indicator.id}
          role="group"
          aria-label={indicator.name}
          className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1"
        >
          <span className="wrap-anywhere">{indicator.name}</span>
          <span className="flex gap-1">
            {DELTAS.map((delta) => {
              const chosen = choice?.id === indicator.id && choice.delta === delta
              return (
                <button
                  key={delta}
                  type="button"
                  aria-pressed={chosen}
                  disabled={!fits(indicator, delta)}
                  onClick={() => setChoice(chosen ? null : { id: indicator.id, delta })}
                  className={`w-10 border-2 py-1 font-mono font-bold disabled:cursor-not-allowed disabled:opacity-35 ${
                    chosen
                      ? 'border-accent bg-accent text-night'
                      : 'border-line bg-night enabled:hover:border-accent'
                  }`}
                >
                  {delta > 0 ? `+${delta}` : `−${-delta}`}
                </button>
              )
            })}
          </span>
        </div>
      ))}
      <label className="block">
        <span className="text-sm text-muted">Motivering</span>
        <input
          required
          maxLength={MAX_REASON}
          placeholder="Varför ändras läget?"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          className="mt-1 block w-full border border-line bg-night px-3 py-2"
        />
      </label>
      <Button secondary disabled={saving || !valid}>
        Spara ändring
      </Button>
      {!valid && <p className="text-sm text-muted">Välj först ett steg på en indikator.</p>}
    </form>
  )
}

export default IndicatorChangeForm
