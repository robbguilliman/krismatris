import { useEffect, useState } from 'react'
import Dice from './Dice.jsx'
import { formatModifier } from './cardEffect.js'
import { describeModifier, totalModifier } from './modifier.js'
import { playDice, playOutcome } from './sounds.js'

const ROLL_TIME = 1000 // millisekunder

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

// Visar slag, modifierare och stämpel för en avgjord handling.
// animate är true när handlingen avgjordes alldeles nyss: tärningarna rullar först,
// sedan visas summan och stämpeln slår ned.
function Outcome({ action, animate = false }) {
  const [rolling, setRolling] = useState(animate && !reducedMotion())

  useEffect(() => {
    if (!animate) return
    const rollTime = reducedMotion() ? 0 : ROLL_TIME
    const timers = [
      setTimeout(playDice, 0),
      setTimeout(() => {
        setRolling(false)
        playOutcome(action.success)
      }, rollTime),
    ]
    return () => timers.forEach(clearTimeout) // om kortet försvinner innan tärningarna stannat
  }, [animate, action.success])

  const total = action.roll + action.modifier
  const parts = totalModifier(
    action.argument_modifier,
    action.card_modifier,
    action.ability_modifier,
  )
  // När summan har begränsats visas delarna på en egen rad, annars direkt i uträkningen.
  const capped = parts.uncapped !== action.modifier
  const extras = [
    [parts.card, 'kort'],
    [parts.ability, 'förmåga'],
  ].filter(([value]) => !capped && value !== 0)
  // '+1' blir '+ 1', så att raden läses som en uträkning.
  const term = (value) => formatModifier(value).replace(/^./, '$& ')
  const stampColor = action.success
    ? 'border-green-500 bg-green-500/10 text-green-400'
    : 'border-red-500 bg-red-500/10 text-red-400'

  return (
    <div className="flex flex-col items-start gap-3 border-t border-line pt-4 pb-2">
      {animate && <Dice roll={action.roll} seed={action.id} />}
      {/* invisible håller platsen, så att inget hoppar när utfallet visas. */}
      <p className={`font-mono ${rolling ? 'invisible' : ''}`}>
        Slag {action.roll} {term(capped ? action.modifier : parts.argument)}
        {extras.length > 0 && ' (argument)'}
        {extras.map(([value, source]) => ` ${term(value)} (${source})`)} ={' '}
        <strong className="text-2xl">{total}</strong>
      </p>
      {capped && (
        <p className={`font-mono text-sm text-muted ${rolling ? 'invisible' : ''}`}>
          {describeModifier(parts)}
        </p>
      )}
      <span
        className={`-rotate-6 border-4 px-3 py-1 font-mono text-xl font-bold tracking-wider ${stampColor} ${
          rolling ? 'invisible' : animate ? 'motion-safe:animate-stamp' : ''
        }`}
      >
        {action.success ? 'LYCKAD' : 'MISSLYCKAD'}
      </span>
    </div>
  )
}

export default Outcome
