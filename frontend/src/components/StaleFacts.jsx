import ConfirmButton from './ConfirmButton.jsx'
import { contradicts } from './indicatorLevel.js'

// Fakta från draget som inte stämmer med mätaren, oftast för att en ändring har ångrats.
// Äldre fakta tar LevelSuggestions hand om. usedIds är fakta som någon handling hänvisar till.
function StaleFacts({ scenario, usedIds, onRevoke, onDelete }) {
  return scenario.facts
    .filter(
      (fact) =>
        fact.revoked_turn === null &&
        fact.created_turn === scenario.current_turn &&
        scenario.indicators.some((indicator) => contradicts(fact, indicator)),
    )
    .map((fact) => (
      <p key={fact.id} className="border border-accent bg-panel p-3">
        Faktumet <strong>{fact.text}</strong> stämmer inte längre med mätaren.{' '}
        {usedIds.includes(fact.id) ? (
          <ConfirmButton
            label="Upphäv"
            confirmLabel="Ja, upphäv"
            onConfirm={() => onRevoke(fact.id, null)}
          />
        ) : (
          <ConfirmButton
            label="Ta bort"
            confirmLabel="Ja, ta bort"
            onConfirm={() => onDelete(fact.id)}
          />
        )}
      </p>
    ))
}

export default StaleFacts
