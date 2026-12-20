import ActionItemButton from './ActionItemButton.jsx'
import Feature from './Feature.jsx'
import SectionTitle from './SectionTitle.jsx'
import { INSIGHT_KINDS } from './insightKinds.js'
import { showAction } from './showAction.js'

// Spelets insikter, per typ och sedan per drag. turns och items (åtgärderna) kommer från rapporten.
// onAddItem får fälten till en ny åtgärd.
function InsightReport({ turns, actors, items, onAddItem }) {
  const actions = turns.flatMap((turn) => turn.actions)
  const kinds = INSIGHT_KINDS.map((kind) => ({
    ...kind,
    turns: turns
      .map(({ turn, insights }) => ({
        turn,
        insights: insights.filter((insight) => insight.kind === kind.value),
      }))
      .filter(({ insights }) => insights.length > 0),
  })).filter((kind) => kind.turns.length > 0)

  if (kinds.length === 0) return null

  function actionLabel(actionId) {
    const action = actions.find((item) => item.id === actionId)
    return `${actors.find((actor) => actor.id === action.actor_id).name}, drag ${action.turn}`
  }

  return (
    <section>
      <SectionTitle>Insikter</SectionTitle>
      <div className="grid items-start gap-4 lg:grid-cols-3">
        {kinds.map((kind) => (
          <div key={kind.value} className="panel space-y-4 p-4">
            <h3 className="font-mono text-lg font-bold text-accent">{kind.plural}</h3>
            {kind.turns.map(({ turn, insights }) => (
              <div key={turn}>
                <h4 className="font-mono text-sm text-muted">Drag {turn}</h4>
                <ul className="mt-1 space-y-3">
                  {insights.map((insight) => (
                    <li key={insight.id} className="border-l-2 border-line pl-3 wrap-anywhere">
                      <p className="text-lg leading-snug">{insight.text}</p>
                      {insight.action_id && (
                        <button
                          type="button"
                          onClick={() => showAction(insight.action_id)}
                          className="text-left text-sm text-accent underline underline-offset-4"
                        >
                          {actionLabel(insight.action_id)}
                        </button>
                      )}
                      <Feature name="action_items">
                        <div>
                          <ActionItemButton
                            saved={items.filter((item) => item.insight_id === insight.id).length}
                            onSave={(fields) => onAddItem({ ...fields, insight_id: insight.id })}
                          />
                        </div>
                      </Feature>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        ))}
      </div>
    </section>
  )
}

export default InsightReport
