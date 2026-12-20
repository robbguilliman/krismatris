import { CardsIcon, DieIcon, FlagIcon, ForwardIcon, ObjectionIcon } from './icons.jsx'
import { STEP_NAMES } from './turnPhase.js'

// En ikon och en text per steg, i samma ordning som STEP_NAMES.
const STEPS = [
  [CardsIcon, 'Läs läget. Dra ett händelsekort om ni vill.'],
  [FlagIcon, 'Varje part skriver vad den gör och varför det borde lyckas. Sedan visas alla handlingar samtidigt.'],
  [ObjectionIcon, 'De andra parterna invänder mot varje handling.'],
  [DieIcon, 'Starka argument ger plus. Två tärningar: 7 eller mer lyckas. Spelledaren berättar vad som hände.'],
  [ForwardIcon, 'Utfallet blir det nya läget, och nästa drag börjar.'],
]

// Startsidans översikt över stegen i ett drag, hopfälld från början.
function TurnSteps() {
  return (
    <details className="panel px-6 py-4">
      <summary className="cursor-pointer font-mono text-lg font-bold text-accent">
        Så går ett drag till
      </summary>
      <ol className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {STEP_NAMES.map((name, index) => {
          const [StepIcon, text] = STEPS[index]
          return (
            <li key={name} className="space-y-2 border border-line bg-night p-5 max-sm:p-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm text-muted">0{index + 1}</span>
                <StepIcon />
              </div>
              <h3 className="font-semibold">{name}</h3>
              <p className="text-sm text-muted">{text}</p>
            </li>
          )
        })}
      </ol>
    </details>
  )
}

export default TurnSteps
