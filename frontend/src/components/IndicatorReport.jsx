import IndicatorChangeList from './IndicatorChangeList.jsx'
import IndicatorChart from './IndicatorChart.jsx'
import SectionTitle from './SectionTitle.jsx'

// Lägets utveckling i siffror: diagrammet och varje ändring med sin motivering.
// turns och indicators kommer från rapporten.
function IndicatorReport({ turns, indicators, actors }) {
  if (indicators.length === 0) return null

  const actions = turns.flatMap((turn) => turn.actions)
  const changedTurns = turns
    .map(({ turn }) => turn)
    .filter((turn) =>
      indicators.some((indicator) => indicator.changes.some((change) => change.turn === turn)),
    )

  // Vem som låg bakom ändringen.
  function sourceOf(change) {
    const action = actions.find((item) => item.id === change.action_id)
    return action ? actors.find((actor) => actor.id === action.actor_id).name : 'Spelledaren'
  }

  return (
    <section className="max-w-5xl">
      <SectionTitle>Lägets utveckling i siffror</SectionTitle>
      <div className="panel p-4">
        <IndicatorChart indicators={indicators} />
      </div>
      {changedTurns.length === 0 && <p className="mt-4 text-muted">Inga ändringar än.</p>}
      <div className="mt-4 space-y-4">
        {changedTurns.map((turn) => (
          <div key={turn} className="border-l-2 border-line pl-4 text-lg">
            <h3 className="mb-1 font-mono text-lg font-bold">Drag {turn}</h3>
            <IndicatorChangeList
              indicators={indicators}
              filter={(change) => change.turn === turn}
              sourceOf={sourceOf}
            />
          </div>
        ))}
      </div>
    </section>
  )
}

export default IndicatorReport
