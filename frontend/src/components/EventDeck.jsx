import { useState } from 'react'
import Button from './Button.jsx'
import EventCard from './EventCard.jsx'

// Kortleken i lägesfältet. cards är korten som har dragits i det aktuella draget.
// turnOpen är false när draget har börjat avgöras. Då är leken låst till nästa drag.
function EventDeck({ cards, actors, cardsLeft, turnOpen, onDraw }) {
  const [initialIds] = useState(cards.map((card) => card.id)) // dragna innan sidan öppnades
  const [drawing, setDrawing] = useState(false)

  async function handleDraw() {
    setDrawing(true)
    await onDraw()
    setDrawing(false)
  }

  return (
    <div className="flex flex-wrap items-center gap-6">
      <div className="space-y-2">
        <Button disabled={drawing || cardsLeft === 0 || !turnOpen} onClick={handleDraw}>
          Dra kort
        </Button>
        <p className="font-mono text-sm text-muted">
          {cardsLeft === 0 ? 'Leken är tom' : `${cardsLeft} kort kvar`}
        </p>
        {!turnOpen && cardsLeft > 0 && <p className="text-sm text-muted">Låst till nästa drag</p>}
      </div>
      {cards.length === 0 && <p className="text-muted">Inget händelsekort draget i det här draget.</p>}
      {cards.map((card) => (
        <EventCard
          key={card.id}
          card={card}
          actors={actors}
          animate={!initialIds.includes(card.id)}
        />
      ))}
    </div>
  )
}

export default EventDeck
