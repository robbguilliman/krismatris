import { useState } from 'react'
import ActionCard from './ActionCard.jsx'
import ActionForm from './ActionForm.jsx'
import Button from './Button.jsx'
import StatusLamp from './StatusLamp.jsx'
import { cardEffectFor, formatModifier } from './cardEffect.js'

// actions är aktörens handlingar i det aktuella draget.
// turnOpen är false när draget har börjat avgöras. Då får inget läggas till.
// cards är händelsekorten som har dragits i draget.
// canAdjudicate är true när alla aktörer har lagt sina handlingar.
function ActorColumn({
  actor,
  actions,
  cards,
  turnOpen,
  canAdjudicate,
  onCreateAction,
  onUpdateAction,
  onAdjudicate,
}) {
  const [addingExtra, setAddingExtra] = useState(false)
  const cardEffect = cardEffectFor(actor.id, cards)
  const showForm = turnOpen && (actions.length === 0 || addingExtra)

  async function handleCreate(fields) {
    const saved = await onCreateAction({ actor_id: actor.id, ...fields })
    if (saved) setAddingExtra(false)
    return saved
  }

  return (
    <section
      className="actor-surface p-4"
      style={{ '--actor': actor.color }}
    >
      <StatusLamp actions={actions} />
      <h3 className="mt-2 font-mono text-lg font-bold">{actor.name}</h3>
      <p className="mt-1 text-sm text-muted">{actor.goal || 'Inget mål angivet'}</p>
      {cardEffect !== 0 && (
        <p className="mt-3 inline-block bg-ink px-2 py-1 font-mono text-sm font-bold text-night">
          Händelsekort {formatModifier(cardEffect)} på slaget
        </p>
      )}

      <div className="mt-4 space-y-4">
        {actions.map((action) => (
          <ActionCard
            key={action.id}
            action={action}
            canAdjudicate={canAdjudicate}
            onUpdate={onUpdateAction}
            onAdjudicate={onAdjudicate}
          />
        ))}
        {showForm && (
          <ActionForm
            onSave={handleCreate}
            onCancel={addingExtra ? () => setAddingExtra(false) : undefined}
          />
        )}
        {turnOpen && !showForm && (
          <Button secondary onClick={() => setAddingExtra(true)}>
            Lägg till en handling till
          </Button>
        )}
      </div>
    </section>
  )
}

export default ActorColumn
