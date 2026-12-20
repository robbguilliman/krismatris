import { useState } from 'react'
import Button from './Button.jsx'
import EventCard from './EventCard.jsx'
import SectionTitle from './SectionTitle.jsx'
import { playCard } from './sounds.js'

// Kortleken. cards är korten som har dragits i det aktuella draget.
// turnOpen är false när draget har börjat avgöras. Då är leken låst till nästa drag,
// om inte spelledaren går förbi regeln.
function EventDeck({ cards, actors, cardsLeft, turnOpen, onDraw, onReturn }) {
  const [initialIds] = useState(cards.map((card) => card.id)) // dragna innan sidan öppnades
  const [drawing, setDrawing] = useState(false)

  async function handleDraw() {
    setDrawing(true)
    if (await onDraw()) playCard()
    setDrawing(false)
  }

  return (
    <section aria-label="Händelsekort">
      <SectionTitle>Händelsekort</SectionTitle>
      <div className="panel flex flex-wrap items-center gap-6 px-6 py-5">
        <div className="space-y-2">
          <Button
            secondary
            disabled={drawing || cardsLeft === 0}
            blocked={!turnOpen && cardsLeft > 0}
            onClick={handleDraw}
          >
            Dra kort
          </Button>
          <p className="font-mono text-sm text-muted">
            {cardsLeft === 0 ? 'Leken är tom' : `${cardsLeft} kort kvar`}
          </p>
          <p className="max-w-56 text-sm text-muted">
            En oväntad händelse. Vissa kort ger plus eller minus på slagen i draget.
          </p>
          {!turnOpen && cardsLeft > 0 && <p className="text-sm text-muted">Låst till nästa drag</p>}
        </div>
        {cards.length === 0 && <p className="text-muted">Inget händelsekort draget i det här draget.</p>}
        {cards.map((card) => (
          <div key={card.id} className="max-w-sm space-y-2">
            <EventCard card={card} actors={actors} animate={!initialIds.includes(card.id)} />
            <Button secondary onClick={() => onReturn(card.id)}>
              {card.improvised_turn === null ? 'Lägg tillbaka kortet' : 'Ta bort kortet'}
            </Button>
          </div>
        ))}
      </div>
    </section>
  )
}

export default EventDeck
