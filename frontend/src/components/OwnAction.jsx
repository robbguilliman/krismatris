import { useState } from 'react'
import ActionForm from './ActionForm.jsx'
import Button from './Button.jsx'
import CapabilityChip from './CapabilityChip.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import ProjectorAction from './ProjectorAction.jsx'

// Spelarens egen handling och hur långt den har kommit:
// Inlämnad -> Avslöjad -> LYCKAD eller MISSLYCKAD.
// revealed är true när alla aktörer har lagt sina handlingar. Då går den inte att ändra.
function OwnAction({ action, revealed, animate, places, facts, cards, onSave }) {
  const [editing, setEditing] = useState(false)
  const [settled, setSettled] = useState(false) // true när tärningarna har stannat
  const decided = action.roll !== null
  const showOutcome = decided && (!animate || settled)
  const outcome = action.success ? 'LYCKAD' : 'MISSLYCKAD'

  const steps = [
    { name: 'Inlämnad', reached: true },
    { name: 'Avslöjad', reached: revealed },
    { name: showOutcome ? outcome : 'Avgjord', reached: showOutcome },
  ]
  const wished = cards.filter((card) => action.chosen_capability_ids.includes(card.id))

  async function handleSave(fields) {
    const saved = await onSave(action.id, fields)
    if (saved) setEditing(false)
    return saved
  }

  return (
    <div className="space-y-4">
      <ol className="flex flex-wrap gap-2 font-mono text-sm" aria-label="Handlingens status">
        {steps.map(({ name, reached }) => (
          <li
            key={name}
            className={`border-t-4 px-2 py-1 ${
              reached ? 'border-accent font-bold text-accent' : 'border-line text-muted'
            }`}
          >
            {reached && '✓ '}
            {name}
            {!reached && <span className="sr-only"> (inte än)</span>}
          </li>
        ))}
      </ol>

      {editing && !revealed ? (
        <ActionForm
          action={action}
          places={places}
          facts={facts.filter((fact) => fact.revoked_turn === null)}
          hand={cards.filter((card) => card.in_hand && card.uses_left !== 0)}
          submitLabel="Spara ändringen"
          onSave={handleSave}
          onCancel={() => setEditing(false)}
        />
      ) : (
        <>
          <ProjectorAction
            action={action}
            facts={facts}
            animate={animate}
            onSettled={setSettled}
          />
          {!decided && wished.length > 0 && (
            <div>
              <h4 className="mb-1 font-mono text-sm text-accent">Önskade förmågekort</h4>
              <div className="flex flex-wrap gap-2">
                {wished.map((card) => (
                  <CapabilityChip key={card.id} card={card} />
                ))}
              </div>
            </div>
          )}
          <PlayerCounters counters={action.player_counters} />
          {!revealed && (
            <>
              <Button secondary type="button" onClick={() => setEditing(true)}>
                Ändra handlingen
              </Button>
              <p className="text-sm text-muted">
                Går att ändra tills alla har lagt sina handlingar. Då avslöjas de samtidigt.
              </p>
            </>
          )}
        </>
      )}
    </div>
  )
}

export default OwnAction
