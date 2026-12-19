import CapabilityChip from './CapabilityChip.jsx'

// Brickor att slå på och av när en handling avgörs. pick kommer från pickCapabilities.
// wishedIds är korten som spelaren själv vill använda.
function CapabilityPicker({ hand, pick, wishedIds, onToggle }) {
  // Kort med samma förklaring samlas på en rad.
  const reasons = [...new Set(Object.values(pick.blocked))]

  return (
    <fieldset className="space-y-2">
      <legend className="mb-1 text-sm text-muted">
        Förmågekort som passar handlingen. Spelledaren bedömer.
      </legend>
      <div className="flex flex-wrap gap-2">
        {hand.map((card) => (
          <CapabilityChip
            key={card.id}
            card={card}
            showValue
            spent={card.uses_left === 0}
            note={wishedIds.includes(card.id) ? 'Önskas' : undefined}
            pressed={pick.selected.includes(card)}
            disabled={card.id in pick.blocked}
            onClick={() => onToggle(card.id)}
          />
        ))}
      </div>
      {reasons.map((reason) => (
        <p key={reason} className="text-sm text-muted">
          {hand
            .filter((card) => pick.blocked[card.id] === reason)
            .map((card) => card.name)
            .join(', ')}
          : {reason}
        </p>
      ))}
      {pick.selected.length > pick.counted.length && (
        <p className="text-sm text-muted">
          Valda kort räcker inte: summan är −3 ändå. De räknas inte och förbrukas inte.
        </p>
      )}
    </fieldset>
  )
}

export default CapabilityPicker
