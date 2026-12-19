import SectionTitle from './SectionTitle.jsx'
import { showAction } from './showAction.js'

// Typerna från servern, i den ordning de räknas upp.
const KINDS = [
  ['justering', 'Justering'],
  ['utan tärning', 'Avgjort utan tärning'],
  ['regel', 'Gick förbi en regel'],
  ['återöppnat', 'Återöppnat avgörande'],
  ['kort tillbaka', 'Kort tillbaka'],
  ['improviserat', 'Improviserat'],
  ['händelse', 'Spelledarhändelse'],
  ['läge', 'Byte av läge'],
]

// Allt som spelledaren har gjort utöver reglerna, med motivering. interventions, turns och
// actors kommer från rapporten.
function InterventionReport({ interventions, turns, actors }) {
  if (interventions.length === 0) return null

  const actions = turns.flatMap((turn) => turn.actions)
  const actorNameOf = (actionId) => {
    const action = actions.find((item) => item.id === actionId)
    return actors.find((actor) => actor.id === action.actor_id).name
  }
  const counts = KINDS.map(([kind, label]) => [
    label,
    interventions.filter((item) => item.kind === kind).length,
  ]).filter(([, count]) => count > 0)

  return (
    <section>
      <SectionTitle>Spelledarens ingrepp</SectionTitle>
      <ul className="mb-4 flex flex-wrap gap-2" aria-label="Antal per slag">
        {counts.map(([label, count]) => (
          <li key={label} className="border border-line bg-panel px-3 py-1">
            {label} <strong className="font-mono text-accent">{count}</strong>
          </li>
        ))}
      </ul>
      <ol className="max-w-4xl space-y-3">
        {interventions.map((item) => (
          <li key={item.id} className="border-l-4 border-accent bg-panel px-4 py-3 wrap-anywhere">
            <p className="flex flex-wrap gap-x-3 font-mono text-sm text-muted">
              <span>Drag {item.turn}</span>
              <span>{KINDS.find(([kind]) => kind === item.kind)[1]}</span>
              {item.action_id && (
                <button
                  type="button"
                  onClick={() => showAction(item.action_id)}
                  className="text-accent underline underline-offset-4"
                >
                  {actorNameOf(item.action_id)}
                </button>
              )}
            </p>
            <p>
              {item.kind === 'regel' && 'Regeln: '}
              {item.description}
            </p>
            <p className="text-lg leading-snug">
              <span className="text-sm text-muted">Motivering: </span>
              {item.reason}
            </p>
          </li>
        ))}
      </ol>
    </section>
  )
}

export default InterventionReport
