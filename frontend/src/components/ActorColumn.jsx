import { useState } from 'react'
import ActionCard from './ActionCard.jsx'
import ActionForm from './ActionForm.jsx'
import Button from './Button.jsx'

// actions är aktörens handlingar i det aktuella draget.
// turnOpen är false när draget har börjat avgöras. Då får inget läggas till.
// canAdjudicate är true när alla aktörer har lagt sina handlingar.
function ActorColumn({
  actor,
  actions,
  turnOpen,
  canAdjudicate,
  onCreateAction,
  onUpdateAction,
  onAdjudicate,
}) {
  const [addingExtra, setAddingExtra] = useState(false)
  const showForm = turnOpen && (actions.length === 0 || addingExtra)

  async function handleCreate(fields) {
    const saved = await onCreateAction({ actor_id: actor.id, ...fields })
    if (saved) setAddingExtra(false)
    return saved
  }

  return (
    <section
      className="rounded border border-l-8 border-neutral-800 bg-neutral-900 p-4"
      style={{ borderLeftColor: actor.color }}
    >
      <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
      <p className="mt-1 text-sm text-neutral-300">{actor.goal || 'Inget mål angivet'}</p>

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
