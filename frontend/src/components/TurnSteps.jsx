import {
  CardsIcon,
  DieIcon,
  FlagIcon,
  ForwardIcon,
  ObjectionIcon,
  PinIcon,
  RevealIcon,
} from './icons.jsx'
import SectionTitle from './SectionTitle.jsx'
import { STEP_NAMES } from './turnPhase.js'

// En ikon och en text per steg, i samma ordning som STEP_NAMES.
const STEPS = [
  [CardsIcon, 'Läs läget. Dra ett händelsekort om ni vill.'],
  [FlagIcon, 'Varje part säger vad den gör och varför det borde lyckas.'],
  [RevealIcon, 'Spelledaren visar alla handlingar samtidigt.'],
  [ObjectionIcon, 'De andra parterna invänder mot varje handling.'],
  [DieIcon, 'Starka argument ger plus. Två tärningar: 7 eller mer lyckas.'],
  [PinIcon, 'Spelledaren berättar utfallet och flyttar markörerna.'],
  [ForwardIcon, 'När allt är avgjort börjar nästa drag.'],
]

// Startsidans översikt över stegen i ett drag.
function TurnSteps() {
  return (
    <section>
      <SectionTitle>Så går ett drag till</SectionTitle>
      <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 2xl:grid-cols-7">
        {STEP_NAMES.map((name, index) => {
          const [StepIcon, text] = STEPS[index]
          return (
            <li key={name} className="space-y-2 border border-line bg-panel p-5">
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
    </section>
  )
}

export default TurnSteps
