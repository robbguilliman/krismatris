import TurnActions from './TurnActions.jsx'
import SectionTitle from './SectionTitle.jsx'

// Avslutade drag, det senaste först.
function Timeline({
  actors,
  actions,
  cards,
  events,
  moves,
  facts,
  indicators,
  turnLabels = {},
  onUpdateAction,
  onAddInsight,
}) {
  const turns = [...new Set([...actions, ...events].map(({ turn }) => turn))].sort((a, b) => b - a)

  return (
    <section>
      <SectionTitle>Tidslinje</SectionTitle>
      {turns.length === 0 && <p className="text-muted">Inga avslutade drag än.</p>}
      <ol className="space-y-6">
        {turns.map((turn) => (
          <TurnActions
            key={turn}
            turn={turn}
            turnLabel={turnLabels[String(turn)]}
            actors={actors}
            actions={actions.filter((action) => action.turn === turn)}
            cards={cards.filter((card) => card.drawn_turn === turn)}
            events={events.filter((event) => event.turn === turn)}
            moves={moves.filter((move) => move.turn === turn)}
            facts={facts}
            indicators={indicators}
            onUpdateAction={onUpdateAction}
            onAddInsight={onAddInsight}
          />
        ))}
      </ol>
    </section>
  )
}

export default Timeline
