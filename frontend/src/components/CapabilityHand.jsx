import { useState } from 'react'
import CapabilityChip from './CapabilityChip.jsx'
import ReasonButton from './ReasonButton.jsx'
import { formatModifier } from './cardEffect.js'

const isSpent = (card) => card.uses_left === 0 // null betyder obegränsat

// Aktörens förmågekort. Klick på en bricka visar texten, ett kort i taget.
// title är en liten rubrik, om kortleken inte redan står under en egen rubrik.
// onRestore(id, motivering) finns bara i spelledarvyn och ger tillbaka en användning.
function CapabilityHand({ cards, title, showUses = false, onRestore }) {
  const [openId, setOpenId] = useState(null)
  const open = cards.find((card) => card.id === openId)

  return (
    <div className={title ? 'mt-3' : ''}>
      {title && <h4 className="mb-1 font-mono text-sm text-muted">{title}</h4>}
      <div className="flex flex-wrap gap-2">
        {cards.map((card) => (
          <CapabilityChip
            key={card.id}
            card={card}
            spent={isSpent(card)}
            showUses={showUses}
            aria-expanded={card.id === openId}
            onClick={() => setOpenId(card.id === openId ? null : card.id)}
          />
        ))}
      </div>
      {open && (
        <div className="mt-2 border-l-4 border-(--actor) bg-night px-3 py-2">
          <p className="font-bold">
            {open.name} <span className="font-mono">{formatModifier(open.value)}</span>
          </p>
          {open.text && <p>{open.text}</p>}
          <p className="text-sm text-muted">
            {open.uses_left === null
              ? 'Privilegierat: kan användas flera gånger'
              : `Bonus: ${open.uses_left} av ${open.uses} kvar`}
          </p>
          {onRestore && open.uses !== null && open.uses_left < open.uses && (
            <div className="mt-2">
              <ReasonButton
                key={open.id}
                label="Ge tillbaka kort"
                note="Aktören får tillbaka en användning. Utfallet där kortet användes ändras inte."
                onConfirm={(reason) => onRestore(open.id, reason)}
              />
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default CapabilityHand
