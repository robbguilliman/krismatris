import { useFeature } from '../features.js'
import Button from './Button.jsx'
import { outcomeInfo } from './modifier.js'
import { isDecided } from './turnPhase.js'

// Sista steget: vad som hände i draget. note påminner om det som kan vara glömt.
// onWrite(aktörens id) öppnar handlingen, så att en berättelse som saknas går att skriva.
function TurnSummary({ scenario, turnActions, note, onWrite }) {
  const graded = useFeature('graded_outcome')

  return (
    <div className="space-y-4">
      <p className="text-muted">{note}</p>
      <ul className="space-y-3">
        {turnActions.map((action) => {
          const actor = scenario.actors.find(({ id }) => id === action.actor_id)
          const info = isDecided(action) ? outcomeInfo(action, graded) : null
          return (
            <li
              key={action.id}
              className="space-y-1 border border-l-6 border-line bg-panel p-4"
              style={{ borderLeftColor: actor.color }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-mono font-bold">{actor.name}</h3>
                {info && (
                  <span className={`border-2 px-2 font-mono text-sm font-bold ${info.style}`}>
                    {info.stamp}
                  </span>
                )}
              </div>
              <p className="text-sm text-muted">{action.description}</p>
              {action.narrative ? (
                <p className="whitespace-pre-line">{action.narrative}</p>
              ) : (
                <Button secondary type="button" onClick={() => onWrite(actor.id)}>
                  Skriv berättelse
                </Button>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

export default TurnSummary
