import { useState } from 'react'
import Button from './Button.jsx'
import CapabilityFields from './CapabilityFields.jsx'
import TextField from './TextField.jsx'
import SectionTitle from './SectionTitle.jsx'

// Blå, gul, grön och röd, som aktörerna i exempelscenariot.
const SUGGESTED_COLORS = ['#3b82f6', '#eab308', '#22c55e', '#ef4444']

const MAX_CAPABILITIES = 4 // samma gräns som i backend
const NEW_CAPABILITY = { name: '', text: '', kind: 'bonus', value: 1, uses: 1 }

// onAdd(actor, capabilities) sparar aktören med sina förmågekort och ger tillbaka true om det gick bra.
function ActorForm({ usedColors, onAdd }) {
  const [name, setName] = useState('')
  const [goal, setGoal] = useState('')
  const [secretGoal, setSecretGoal] = useState('')
  const [capabilities, setCapabilities] = useState([])
  const [chosenColor, setChosenColor] = useState(null)
  const [saving, setSaving] = useState(false)

  const suggestedColor =
    SUGGESTED_COLORS.find((color) => !usedColors.includes(color)) ?? SUGGESTED_COLORS[0]
  const color = chosenColor ?? suggestedColor

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const added = await onAdd(
      { name, goal, color, secret_goal: secretGoal },
      capabilities.map((card) => ({
        ...card,
        uses: card.kind === 'bonus' ? Number(card.uses) : null,
      })),
    )
    setSaving(false)
    if (added) {
      setName('')
      setGoal('')
      setSecretGoal('')
      setCapabilities([])
      setChosenColor(null)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel max-w-xl space-y-3 p-6">
      <SectionTitle>Lägg till aktör</SectionTitle>
      <TextField label="Namn" value={name} onChange={setName} required />
      <TextField label="Mål" value={goal} onChange={setGoal} />
      <TextField
        label="Dolt mål (valfritt, syns inte på projektorn)"
        value={secretGoal}
        onChange={setSecretGoal}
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
      {capabilities.map((capability, index) => (
        <CapabilityFields
          key={index}
          number={index + 1}
          capability={capability}
          onChange={(changed) =>
            setCapabilities(capabilities.map((card, i) => (i === index ? changed : card)))
          }
          onRemove={() => setCapabilities(capabilities.filter((_, i) => i !== index))}
        />
      ))}
      {capabilities.length < MAX_CAPABILITIES && (
        <div className="space-y-1">
          <Button
            secondary
            type="button"
            onClick={() => setCapabilities([...capabilities, NEW_CAPABILITY])}
          >
            Nytt förmågekort
          </Button>
          <p className="text-sm text-muted">
            Valfritt, högst {MAX_CAPABILITIES} per aktör. Ger plus på slag där kortet passar.
          </p>
        </div>
      )}
      <Button disabled={saving}>Lägg till</Button>
    </form>
  )
}

export default ActorForm
