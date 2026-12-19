import Button from './Button.jsx'
import SectionTitle from './SectionTitle.jsx'
import { missingActors } from './turnPhase.js'

const ALL_DECIDED = 6 // från steg 6 är alla handlingar avgjorda

// Knappen till nästa drag, och vad som återstår. phase kommer från turnPhase, så att texten
// alltid är densamma som i stegraden.
// skippedIds är aktörer utan handling som spelledaren har gått vidare utan.
function TurnStatus({ phase, actors, turnActions, skippedIds, onNextTurn }) {
  const missing = missingActors(actors, turnActions, skippedIds).length
  const decided = turnActions.filter((action) => action.success !== null).length
  const total = turnActions.length + missing // den som saknar handling räknas också

  return (
    <section aria-label="Avsluta draget">
      <SectionTitle>Avsluta draget</SectionTitle>
      <div className="panel flex flex-wrap items-center gap-x-6 gap-y-3 p-5">
        <Button blocked={phase.step < ALL_DECIDED} onClick={onNextTurn}>
          Nästa drag
        </Button>
        <div className="min-w-0 flex-1 basis-60 space-y-2">
          <p className="text-lg">{phase.instruction}</p>
          {total > 0 && (
            <div className="flex items-center gap-3">
              <div className="flex h-2 flex-1 gap-1" aria-hidden="true">
                {Array.from({ length: total }, (_, index) => (
                  <span key={index} className={`flex-1 ${index < decided ? 'bg-accent' : 'bg-line'}`} />
                ))}
              </div>
              <p className="font-mono text-sm text-muted">
                {decided} av {total} avgjorda
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

export default TurnStatus
