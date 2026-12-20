import Button from './Button.jsx'
import { isDecided } from './turnPhase.js'

// Sista steget: vad som hände i draget. note påminner om det som kan vara glömt.
// onWrite(aktörens id) öppnar handlingen, så att en berättelse som saknas går att skriva.
function TurnSummary({ scenario, turnActions, note, onWrite }) {
  return (
    <div className="space-y-4">
      <p className="text-muted">{note}</p>
      <ul className="space-y-3">
        {turnActions.map((action) => {
          const actor = scenario.actors.find(({ id }) => id === action.actor_id)
          return (
            <li
              key={action.id}
              className="space-y-1 border border-l-6 border-line bg-panel p-4"
              style={{ borderLeftColor: actor.color }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-mono font-bold">{actor.name}</h3>
                {isDecided(action) && (
                  <span
                    className={`border-2 px-2 font-mono text-sm font-bold ${
                      action.success
                        ? 'border-green-500 text-green-400'
                        : 'border-red-500 text-red-400'
                    }`}
                  >
                    {action.success ? 'LYCKAD' : 'MISSLYCKAD'}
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
      <p className="text-sm text-muted">
        Var det sista draget?{' '}
        <a
          href={`#/scenarios/${scenario.id}/report`}
          className="font-mono text-accent underline underline-offset-4"
        >
          Gå till efterhandsanalysen
        </a>
      </p>
    </div>
  )
}

export default TurnSummary
