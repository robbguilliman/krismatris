import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'
import SectionTitle from './SectionTitle.jsx'

// Blå, gul, grön och röd, som aktörerna i exempelscenariot.
const SUGGESTED_COLORS = ['#3b82f6', '#eab308', '#22c55e', '#ef4444']

// onAdd sparar aktören och ger tillbaka true om det gick bra.
function ActorForm({ usedColors, onAdd }) {
  const [name, setName] = useState('')
  const [goal, setGoal] = useState('')
  const [ability, setAbility] = useState('')
  const [chosenColor, setChosenColor] = useState(null)
  const [saving, setSaving] = useState(false)

  const suggestedColor =
    SUGGESTED_COLORS.find((color) => !usedColors.includes(color)) ?? SUGGESTED_COLORS[0]
  const color = chosenColor ?? suggestedColor

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const added = await onAdd({ name, goal, color, ability: ability.trim() })
    setSaving(false)
    if (added) {
      setName('')
      setGoal('')
      setAbility('')
      setChosenColor(null)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel max-w-xl space-y-3 p-6">
      <SectionTitle>Lägg till aktör</SectionTitle>
      <TextField label="Namn" value={name} onChange={setName} required />
      <TextField label="Mål" value={goal} onChange={setGoal} />
      <TextField
        label="Förmåga (valfritt, ger +1 på ett slag, en gång per spel)"
        value={ability}
        onChange={setAbility}
      />
      <label className="flex items-center gap-3 text-sm text-muted">
        Färg
        <input
          type="color"
          value={color}
          onChange={(event) => setChosenColor(event.target.value)}
          className="h-9 w-16 cursor-pointer"
        />
      </label>
      <Button disabled={saving}>Lägg till</Button>
    </form>
  )
}

export default ActorForm
