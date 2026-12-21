import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import FactForm from './FactForm.jsx'
import FoldHeading from './FoldHeading.jsx'

// Vad handlingen ändrade i läget. facts är alla fakta, även upphävda. Misslyckades handlingen
// säger en regel nej, och då frågar OverrideDialog efter en motivering.
// Formuläret är hopfällt tills man klickar på rubriken. Det som är sparat syns alltid.
// Utan onAdd går det bara att läsa (i tidslinjen och efterhandsanalysen).
function FactResult({ actionId, facts, onAdd, onRevoke }) {
  const [open, setOpen] = useState(false)
  const [choosing, setChoosing] = useState(false)
  const created = facts.filter((fact) => fact.source_action_id === actionId)
  const revoked = facts.filter((fact) => fact.revoked_by_action_id === actionId)
  const others = facts.filter(
    (fact) => fact.revoked_turn === null && fact.source_action_id !== actionId,
  )

  if (!onAdd && created.length + revoked.length === 0) return null

  return (
    <div className="space-y-2">
      <FoldHeading open={open} onToggle={onAdd && (() => setOpen(!open))}>
        Fakta – vad blev sant?
      </FoldHeading>
      <ul className="space-y-1 wrap-anywhere empty:hidden">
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
        <div hidden={!open} className="space-y-2">
          <FactForm
            label="Ett nytt faktum som alla kan bygga på"
            onAdd={(text) => onAdd({ text, source_action_id: actionId })}
          />
          {others.length > 0 && (
            <Button
              secondary
              type="button"
              aria-expanded={choosing}
              onClick={() => setChoosing(!choosing)}
            >
              Stämmer något inte längre?
            </Button>
          )}
          {choosing && (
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
      )}
    </div>
  )
}

export default FactResult
