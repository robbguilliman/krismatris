import { useState } from 'react'
import { useFeature } from '../features.js'
import ActionForm from './ActionForm.jsx'
import Button from './Button.jsx'
import CapabilityChip from './CapabilityChip.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import ProjectorAction from './ProjectorAction.jsx'
import UnsavedDraft from './UnsavedDraft.jsx'
import { formatActionDraft } from './draftText.js'
import { outcomeInfo } from './modifier.js'

// Spelarens egen handling och hur långt den har kommit:
// Inlämnad -> Visad -> LYCKAD eller MISSLYCKAD.
// revealed är true när spelledaren har avslöjat handlingarna. Då går den inte att ändra.
// Spelledaren kan också avgöra den före avslöjandet.
function OwnAction({
  action,
  actors = [],
  turnActions = [],
  revealed,
  animate,
  places,
  facts,
  cards,
  onSave,
}) {
  const [editing, setEditing] = useState(false)
  const [editDraft, setEditDraft] = useState(null)
  const [settled, setSettled] = useState(false) // true när tärningarna har stannat
  const graded = useFeature('graded_outcome')
  const decided = action.success !== null
  const canEdit = !revealed && !decided && Boolean(onSave)
  const showOutcome = decided && (!animate || settled)
  const outcome = outcomeInfo(action, graded).stamp

  const steps = [
    { name: 'Inlämnad', reached: true },
    { name: 'Visad', reached: revealed || decided },
    { name: showOutcome ? outcome : 'Avgjord', reached: showOutcome },
  ]
  const wished = cards.filter((card) => action.chosen_capability_ids.includes(card.id))

  async function handleSave(fields) {
    const saved = await onSave(action.id, fields)
    if (saved) {
      setEditing(false)
      setEditDraft(null)
    }
    return saved
  }

  const lostEditText =
    editing && !canEdit && editDraft ? formatActionDraft(editDraft) : ''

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

      {editing && canEdit ? (
        <ActionForm
          action={action}
          places={places}
          facts={facts.filter((fact) => fact.revoked_turn === null)}
          hand={cards.filter((card) => card.in_hand && card.uses_left !== 0)}
          otherActors={actors.filter((actor) => actor.id !== action.actor_id)}
          submitLabel="Spara ändringen"
          onSave={handleSave}
          onDraftChange={setEditDraft}
          onCancel={() => {
            setEditing(false)
            setEditDraft(null)
          }}
        />
      ) : (
        <>
          {lostEditText && (
            <UnsavedDraft
              reason="Handlingen låstes medan du ändrade den. Här är texten du skrev."
              text={lostEditText}
              onDismiss={() => {
                setEditing(false)
                setEditDraft(null)
              }}
            />
          )}
          <ProjectorAction
            action={action}
            actors={actors}
            turnActions={turnActions}
            revealed={revealed || decided}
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
          {canEdit && (
            <>
              <Button secondary type="button" onClick={() => setEditing(true)}>
                Ändra handlingen
              </Button>
              <p className="text-sm text-muted">
                Går att ändra tills spelledaren visar handlingarna.
              </p>
            </>
          )}
        </>
      )}
    </div>
  )
}

export default OwnAction
