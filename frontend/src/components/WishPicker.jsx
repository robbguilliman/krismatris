import CapabilityChip from './CapabilityChip.jsx'

// Spelarens önskan om förmågekort. Inget förbrukas här, spelledaren väljer vid avgörandet.
function WishPicker({ cards, chosenIds, onChange }) {
  const toggle = (id) =>
    onChange(
      chosenIds.includes(id) ? chosenIds.filter((chosen) => chosen !== id) : [...chosenIds, id],
    )

  return (
    <fieldset>
      <legend className="mb-1 text-sm text-muted">Förmågekort ni vill använda</legend>
      <p className="mb-2 text-sm text-muted">
        Spelledaren bedömer om kortet passar handlingen. Det förbrukas först då.
      </p>
      <div className="flex flex-wrap gap-2">
        {cards.map((card) => (
          <CapabilityChip
            key={card.id}
            card={card}
            showValue
            pressed={chosenIds.includes(card.id)}
            onClick={() => toggle(card.id)}
          />
        ))}
      </div>
    </fieldset>
  )
}

export default WishPicker
