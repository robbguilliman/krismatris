import TurnLine from './TurnLine.jsx'
import { useFeature } from '../features.js'

const STEP_STYLE = {
  done: 'border-line text-muted',
  current: 'border-accent bg-accent/10 font-bold text-accent',
  coming: 'border-line',
}

// Stegraden: var i draget gruppen är och vad som ska göras nu. phase kommer från phaseOf.
// Följer med när sidan rullas, om skärmen är tillräckligt stor. I grundläget visas en enda rad i stället.
function TurnStepper({ phase }) {
  const showsSteps = useFeature('turn_steps')
  if (!showsSteps) return <TurnLine text={phase.line} />

  return (
    <div className="@container z-20 md:[@media(min-height:700px)]:sticky md:[@media(min-height:700px)]:top-0">
      <section className="panel px-4 py-3" aria-label="Steg i draget">
        {/* På en mobil räcker det aktuella steget. */}
        <p className="px-2 font-mono font-bold text-accent md:hidden">
          Steg {phase.step} av {phase.names.length}: {phase.names[phase.step - 1]}
        </p>
        <ol className="grid grid-cols-2 max-md:hidden gap-2 font-mono leading-tight @xl:grid-cols-4 @5xl:grid-cols-7">
          {phase.names.map((name, index) => {
            const number = index + 1
            const state =
              number < phase.step ? 'done' : number === phase.step ? 'current' : 'coming'
            return (
              <li
                key={name}
                aria-current={state === 'current' ? 'step' : undefined}
                className={`flex gap-2 border-t-4 px-2 py-1 ${STEP_STYLE[state]}`}
              >
                <span>{state === 'done' ? '✓' : number}</span>
                <span className="min-w-0">
                  {name}
                  {state === 'done' && <span className="sr-only"> (klart)</span>}
                </span>
              </li>
            )
          })}
        </ol>
        <p className="mt-2 px-2 text-lg" aria-live="polite">
          <strong className="font-mono text-accent">Nu:</strong> {phase.instruction}
        </p>
      </section>
    </div>
  )
}

export default TurnStepper
