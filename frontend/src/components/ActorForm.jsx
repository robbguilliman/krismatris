import { useState } from 'react'
import ActorFields from './ActorFields.jsx'
import Button from './Button.jsx'
import SectionTitle from './SectionTitle.jsx'
import { ACTOR_COLORS, newActor, toCapability } from './setupDraft.js'

// Bara för äldre scenarier som har för få aktörer. Nya får alla aktörer innan spelet startar.
// onAdd(actor, capabilities) sparar aktören med sina förmågekort och ger tillbaka true om det gick bra.
function ActorForm({ usedColors, onAdd }) {
  const [draft, setDraft] = useState(null) // null = inget är ifyllt än
  const [saving, setSaving] = useState(false)

  const freeColor = ACTOR_COLORS.find((color) => !usedColors.includes(color)) ?? ACTOR_COLORS[0]
  const actor = draft ?? newActor(freeColor)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const { name, goal, secret_goal, color, capabilities } = actor
    const added = await onAdd({ name, goal, secret_goal, color }, capabilities.map(toCapability))
    setSaving(false)
    if (added) setDraft(null)
  }

  return (
    <form onSubmit={handleSubmit} className="panel max-w-xl space-y-3 p-6">
      <SectionTitle>Lägg till aktör</SectionTitle>
      <ActorFields actor={actor} onChange={setDraft} />
      <Button disabled={saving}>Lägg till</Button>
    </form>
  )
}

export default ActorForm
