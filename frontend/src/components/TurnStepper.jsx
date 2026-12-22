import StepPath from './StepPath.jsx'
import TurnLine from './TurnLine.jsx'
import { useFeature } from '../features.js'

// Stegraden: var i draget gruppen är och vad som ska göras nu. phase kommer från phaseOf.
// Följer med när sidan rullas, om skärmen är tillräckligt stor. I grundläget visas en enda rad i stället.
function TurnStepper({ phase, instruction }) {
  const showsSteps = useFeature('turn_steps')
  if (!showsSteps) return <TurnLine text={instruction ?? phase.line} />

  return (
    <div className="z-20 md:[@media(min-height:700px)]:sticky md:[@media(min-height:700px)]:top-0">
      <section className="panel space-y-2 px-6 py-3" aria-label="Steg i draget">
        <StepPath step={phase.step} large />
        <p className="text-lg" aria-live="polite">
          <strong className="font-mono text-accent">Nu:</strong> {instruction ?? phase.instruction}
        </p>
      </section>
    </div>
  )
}

export default TurnStepper
