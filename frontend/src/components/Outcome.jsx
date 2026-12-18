import { formatModifier } from './cardEffect.js'

// Visar slag, modifierare och stämpel för en avgjord handling.
// animate låter stämpeln slå ned, när handlingen avgjordes alldeles nyss.
function Outcome({ action, animate = false }) {
  const total = action.roll + action.modifier
  const argumentModifier = action.modifier - action.card_modifier
  // '+1' blir '+ 1', så att raden läses som en uträkning.
  const term = (value) => formatModifier(value).replace(/^./, '$& ')
  const stampColor = action.success
    ? 'border-green-500 bg-green-500/10 text-green-400'
    : 'border-red-500 bg-red-500/10 text-red-400'

  return (
    <div className="flex flex-col items-start gap-3 border-t border-line pt-4 pb-2">
      <p className="font-mono">
        Slag {action.roll} {term(argumentModifier)}
        {action.card_modifier !== 0 && ` (argument) ${term(action.card_modifier)} (kort)`} ={' '}
        <strong className="text-2xl">{total}</strong>
      </p>
      <span
        className={`-rotate-6 border-4 px-3 py-1 font-mono text-xl font-bold tracking-wider ${stampColor} ${animate ? 'motion-safe:animate-stamp' : ''}`}
      >
        {action.success ? 'LYCKAD' : 'MISSLYCKAD'}
      </span>
    </div>
  )
}

export default Outcome
