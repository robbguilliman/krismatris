import { useState } from 'react'
import TextField from './TextField.jsx'

// Blå, gul, grön och röd, som aktörerna i exempelscenariot.
const SUGGESTED_COLORS = ['#3b82f6', '#eab308', '#22c55e', '#ef4444']

// onAdd sparar aktören och ger tillbaka true om det gick bra.
function ActorForm({ usedColors, onAdd }) {
  const [name, setName] = useState('')
  const [goal, setGoal] = useState('')
  const [chosenColor, setChosenColor] = useState(null)
  const [saving, setSaving] = useState(false)

  const suggestedColor =
    SUGGESTED_COLORS.find((color) => !usedColors.includes(color)) ?? SUGGESTED_COLORS[0]
  const color = chosenColor ?? suggestedColor

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const added = await onAdd({ name, goal, color })
    setSaving(false)
    if (added) {
      setName('')
      setGoal('')
      setChosenColor(null)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-xl space-y-3">
      <h2 className="font-mono text-lg">Lägg till aktör</h2>
      <TextField label="Namn" value={name} onChange={setName} required />
      <TextField label="Mål" value={goal} onChange={setGoal} />
      <label className="flex items-center gap-3 text-sm text-neutral-300">
        Färg
        <input
          type="color"
          value={color}
          onChange={(event) => setChosenColor(event.target.value)}
          className="h-9 w-16 cursor-pointer"
        />
      </label>
      <button
        disabled={saving}
        className="rounded bg-neutral-100 px-4 py-2 font-mono text-neutral-950 disabled:opacity-50"
      >
        Lägg till
      </button>
    </form>
  )
}

export default ActorForm
