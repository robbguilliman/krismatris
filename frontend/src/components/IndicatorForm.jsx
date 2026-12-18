import { useState } from 'react'
import Button from './Button.jsx'

const FIELD = 'mt-1 block w-full border border-line bg-night px-3 py-2'

// En ny indikator i ett eget scenario. onAdd(indicator) returnerar true om den sparades.
function IndicatorForm({ onAdd }) {
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [start, setStart] = useState('5')
  const [higherIsBetter, setHigherIsBetter] = useState(true)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    await onAdd({
      name,
      description,
      start_value: Number(start),
      higher_is_better: higherIsBetter,
    })
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <label className="block">
        <span className="text-sm text-muted">Vad ska mätas?</span>
        <input
          autoFocus
          required
          maxLength={30} // samma gräns som i backend
          placeholder="Till exempel: Förtroende"
          value={name}
          onChange={(event) => setName(event.target.value)}
          className={FIELD}
        />
      </label>
      <label className="block">
        <span className="text-sm text-muted">Beskrivning (valfritt)</span>
        <input
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          className={FIELD}
        />
      </label>
      <label className="block">
        <span className="text-sm text-muted">Startvärde, 0 till 10</span>
        <input
          type="number"
          required
          min={0}
          max={10}
          value={start}
          onChange={(event) => setStart(event.target.value)}
          className={FIELD}
        />
      </label>
      <label className="block">
        <span className="text-sm text-muted">Ett högt värde är</span>
        <select
          value={higherIsBetter ? 'bra' : 'dåligt'}
          onChange={(event) => setHigherIsBetter(event.target.value === 'bra')}
          className={FIELD}
        >
          <option value="bra">bra</option>
          <option value="dåligt">dåligt</option>
        </select>
      </label>
      <Button secondary disabled={saving}>
        Spara indikator
      </Button>
    </form>
  )
}

export default IndicatorForm
