// Visar slag, modifierare och stämpel för en avgjord handling.
function Outcome({ action }) {
  const sign = action.modifier < 0 ? '−' : '+'
  const total = action.roll + action.modifier
  const stampColor = action.success
    ? 'border-green-500 text-green-400'
    : 'border-red-500 text-red-400'

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-neutral-800 pt-3">
      <p className="font-mono text-sm text-neutral-300">
        Slag {action.roll} {sign} {Math.abs(action.modifier)} = {total}
      </p>
      <span className={`-rotate-3 border-2 px-2 py-1 font-mono font-bold ${stampColor}`}>
        {action.success ? 'LYCKAD' : 'MISSLYCKAD'}
      </span>
    </div>
  )
}

export default Outcome
