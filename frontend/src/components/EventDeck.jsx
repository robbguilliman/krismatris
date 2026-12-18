import { useState } from 'react'
import Button from './Button.jsx'
import EventCard from './EventCard.jsx'

// Kortleken i lägesfältet. cards är korten som har dragits i det aktuella draget.
function EventDeck({ cards, cardsLeft, onDraw }) {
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
        <Button disabled={drawing || cardsLeft === 0} onClick={handleDraw}>
          Dra kort
        </Button>
        <p className="font-mono text-sm text-muted">
          {cardsLeft === 0 ? 'Leken är tom' : `${cardsLeft} kort kvar`}
        </p>
      </div>
      {cards.length === 0 && <p className="text-muted">Inget händelsekort draget i det här draget.</p>}
      {cards.map((card) => (
        <EventCard key={card.id} card={card} animate={!initialIds.includes(card.id)} />
      ))}
    </div>
  )
}

export default EventDeck
