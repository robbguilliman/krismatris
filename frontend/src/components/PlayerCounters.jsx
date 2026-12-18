import ConfirmButton from './ConfirmButton.jsx'

// Motargument som spelarna har skrivit själva, med namnet på den som skrev.
// onDelete är valfri. ownActorId gör att en spelare bara kan ta bort sina egna.
function PlayerCounters({ counters, ownActorId, onDelete }) {
  if (counters.length === 0) return null

  return (
    <div>
      <h4 className="font-mono text-sm text-accent">Motargument från spelarna</h4>
      <ul className="mt-1 space-y-2">
        {counters.map((counter) => (
          <li key={counter.id} className="border-l-2 border-line pl-3 wrap-anywhere">
            <strong>{counter.actor_name}:</strong> {counter.text}{' '}
            {onDelete && (!ownActorId || ownActorId === counter.actor_id) && (
              <ConfirmButton
                label="Ta bort"
                confirmLabel="Ja, ta bort"
                onConfirm={() => onDelete(counter.id)}
              />
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default PlayerCounters
