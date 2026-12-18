// Visar slag, modifierare och stämpel för en avgjord handling.
function Outcome({ action }) {
  const sign = action.modifier < 0 ? '−' : '+'
  const total = action.roll + action.modifier
  const stampColor = action.success
    ? 'border-green-500 text-green-400'
    : 'border-red-500 text-red-400'

  return (
    <div className="flex flex-col items-start gap-3 border-t border-neutral-700 pt-4 pb-2">
      <p className="font-mono">
        Slag {action.roll} {sign} {Math.abs(action.modifier)} ={' '}
        <strong className="text-xl">{total}</strong>
      </p>
      <span className={`-rotate-6 rounded-sm border-4 px-2 py-1 font-mono text-lg font-bold tracking-wider ${stampColor}`}>
        {action.success ? 'LYCKAD' : 'MISSLYCKAD'}
      </span>
    </div>
  )
}

export default Outcome
