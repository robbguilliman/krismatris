import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import FactForm from './FactForm.jsx'

// Vad en lyckad handling ändrade i läget. facts är alla fakta, även upphävda.
// Utan onAdd går det bara att läsa (i tidslinjen och efterhandsanalysen).
function FactResult({ actionId, facts, onAdd, onRevoke }) {
  const [choosing, setChoosing] = useState(false)
  const created = facts.filter((fact) => fact.source_action_id === actionId)
  const revoked = facts.filter((fact) => fact.revoked_by_action_id === actionId)
  const others = facts.filter(
    (fact) => fact.revoked_turn === null && fact.source_action_id !== actionId,
  )

  if (!onAdd && created.length + revoked.length === 0) return null

  return (
    <div className="space-y-2">
      <h4 className="font-mono text-sm text-accent">Vad blev sant?</h4>
      <ul className="space-y-1 wrap-anywhere">
        {created.map((fact) => (
          <li key={fact.id}>+ {fact.text}</li>
        ))}
        {revoked.map((fact) => (
          <li key={fact.id} className="text-muted">
            − {fact.text} (gäller inte längre)
          </li>
        ))}
      </ul>
      {onAdd && (
        <FactForm
          label="Ett nytt faktum som alla kan bygga på"
          onAdd={(text) => onAdd({ text, source_action_id: actionId })}
        />
      )}
      {onAdd && others.length > 0 && (
        <Button
          secondary
          type="button"
          aria-expanded={choosing}
          onClick={() => setChoosing(!choosing)}
        >
          Stämmer något inte längre?
        </Button>
      )}
      {onAdd && choosing && (
        <ul className="space-y-2">
          {others.map((fact) => (
            <li key={fact.id} className="border-l-2 border-line pl-3 wrap-anywhere">
              {fact.text}{' '}
              <ConfirmButton
                label="Upphäv"
                confirmLabel="Ja, upphäv"
                onConfirm={() => onRevoke(fact.id, actionId)}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default FactResult
