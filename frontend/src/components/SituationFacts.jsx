import { useState } from 'react'
import ConfirmButton from './ConfirmButton.jsx'
import FactForm from './FactForm.jsx'
import Popover from './Popover.jsx'

const VISIBLE = 6

// Läget: det som är sant just nu, det nyaste först. facts är bara de som gäller.
// usedIds är fakta som någon handling hänvisar till. De går att upphäva men inte ta bort.
function SituationFacts({ facts, turn, usedIds, onAdd, onRevoke, onDelete }) {
  const [showAll, setShowAll] = useState(false)
  const [adding, setAdding] = useState(false)
  const newestFirst = [...facts].sort((a, b) => b.created_turn - a.created_turn || a.id - b.id)
  const shown = showAll ? newestFirst : newestFirst.slice(0, VISIBLE)

  async function handleAdd(text) {
    const saved = await onAdd({ text, source_action_id: null })
    if (saved) setAdding(false)
    return saved
  }

  return (
    <section aria-label="Läget" className="relative border-l-2 border-accent pl-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <h2 className="font-mono text-sm tracking-widest text-accent uppercase">Läget</h2>
        <Popover label="Lägg till faktum" open={adding} onOpenChange={setAdding}>
          <FactForm label="Vad är sant nu?" autoFocus onAdd={handleAdd} />
        </Popover>
      </div>
      {facts.length === 0 && <p className="mt-2 text-muted">Inga fakta än.</p>}
      <ul className="mt-2 grid gap-x-8 gap-y-1 xl:grid-cols-2">
        {shown.map((fact) => (
          <li key={fact.id} className="flex flex-wrap items-baseline gap-x-3">
            <span className="min-w-0 text-lg wrap-anywhere">
              {fact.created_turn === turn && (
                <strong className="mr-1 bg-accent px-1.5 font-mono text-sm text-night">NY</strong>
              )}{' '}
              {fact.text}
            </span>
            <ConfirmButton
              label="Upphäv"
              confirmLabel="Ja, upphäv"
              onConfirm={() => onRevoke(fact.id, null)}
            />
            {fact.created_turn === turn && !usedIds.includes(fact.id) && (
              <ConfirmButton
                label="Ta bort"
                confirmLabel="Ja, ta bort"
                onConfirm={() => onDelete(fact.id)}
              />
            )}
          </li>
        ))}
      </ul>
      {facts.length > VISIBLE && (
        <button
          type="button"
          aria-expanded={showAll}
          onClick={() => setShowAll(!showAll)}
          className="mt-2 font-mono text-sm text-accent underline underline-offset-4"
        >
          {showAll ? 'Visa färre' : `Visa alla (${facts.length})`}
        </button>
      )}
    </section>
  )
}

export default SituationFacts
