import { useEffect, useState } from 'react'
import Dice from './Dice.jsx'
import GradeScale from './GradeScale.jsx'
import { useFeature } from '../features.js'
import { formatModifier } from './cardEffect.js'
import { describeModifier, outcomeInfo, totalModifier } from './modifier.js'
import { ROLL_TIME } from './roomSound.js'

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

// Visar slag, modifierare och stämpel för en avgjord handling. Avgjorde spelledaren utan
// tärning finns inget slag, och stämpeln SPELLEDARBESLUT visas.
// Slog gruppen egna tärningar rullar inga digitala, de skulle visa något annat än bordet.
// animate är true när handlingen avgjordes alldeles nyss: tärningarna rullar först,
// sedan visas summan och stämpeln slår ned.
// Ljudet spelas av useRoomSound, inte här.
// onSettled(true) anropas när utfallet syns. Den måste vara samma funktion varje gång.
function Outcome({ action, animate = false, forGm = false, onSettled }) {
  const graded = useFeature('graded_outcome')
  const noDice = action.forced_outcome !== null
  const showDice = !noDice && !action.own_dice
  const [rolling, setRolling] = useState(animate && showDice && !reducedMotion())

  useEffect(() => {
    if (!animate) return
    const rollTime = !showDice || reducedMotion() ? 0 : ROLL_TIME
    const timers = [
      setTimeout(() => {
        onSettled(false) // ett återöppnat avgörande kan redan ha visat ett utfall
      }, 0),
      setTimeout(() => {
        setRolling(false)
        onSettled(true)
      }, rollTime),
    ]
    return () => timers.forEach(clearTimeout) // om kortet försvinner innan tärningarna stannat
  }, [animate, showDice, onSettled])

  const total = action.roll + action.modifier
  // Äldre handlingar kan ha en förmåga i stället för förmågekort.
  const {
    argument_modifier: argument,
    card_modifier: card,
    ability_modifier: bonus,
    gm_modifier: gm,
    coordination_modifier: coordination = 0,
  } = action
  const usedCards = action.capabilities.filter((used) => used.value > 0)
  const legacy = bonus > 0 && usedCards.length === 0
  const capabilities = legacy ? [{ name: 'Förmåga', value: bonus }] : usedCards
  // När summan har begränsats visas delarna på en egen rad, annars direkt i uträkningen.
  const capped = totalModifier(argument, card, bonus, gm, coordination).uncapped !== action.modifier
  const extras = [
    [card, 'kort'],
    [coordination, 'samordning'],
    [bonus, legacy ? 'förmåga' : 'förmågekort'],
    [gm, 'spelledaren'],
  ].filter(([value]) => !capped && value !== 0)
  // '+1' blir '+ 1', så att raden läses som en uträkning.
  const term = (value) => formatModifier(value).replace(/^./, '$& ')
  const info = outcomeInfo(action, graded)
  const rangeNote = !noDice && info.range && info.range !== String(total) ? ` (${info.range})` : ''

  return (
    <div className="flex flex-col items-start gap-3 border-t border-line pt-4 pb-2">
      {animate && showDice && <Dice roll={action.roll} seed={action.id} />}
      {/* invisible håller platsen, så att inget hoppar när utfallet visas. */}
      {noDice ? (
        <p className="border-2 border-accent px-2 font-mono font-bold tracking-wider text-accent">
          SPELLEDARBESLUT
        </p>
      ) : (
        <p className={`font-mono ${rolling ? 'invisible' : ''}`}>
          Slag {action.roll} {term(capped ? action.modifier : argument)}
          {extras.length > 0 && ' (argument)'}
          {extras.map(([value, source]) => ` ${term(value)} (${source})`)} ={' '}
          <strong className="text-2xl">{total}</strong>
        </p>
      )}
      {action.own_dice && <p className="text-sm text-muted">Egna tärningar</p>}
      {capped && !noDice && (
        <p className={`font-mono text-sm text-muted ${rolling ? 'invisible' : ''}`}>
          {describeModifier(argument, card, capabilities, gm, coordination)}
        </p>
      )}
      <span
        className={`-rotate-6 border-4 px-3 py-1 font-mono text-xl font-bold tracking-wider ${info.style} ${
          rolling ? 'invisible' : animate ? 'motion-safe:animate-stamp' : ''
        }`}
      >
        {info.stamp}
      </span>
      {graded && info.impact && !noDice && (
        <div
          className={`w-full space-y-2 border border-line bg-night/60 p-3 ${
            rolling ? 'invisible' : ''
          }`}
        >
          <GradeScale activeId={info.id} />
          <p className="text-sm">
            <strong className="font-mono text-accent">
              {forGm ? `Gör så här (slutsumma ${total}${rangeNote}):` : `Vad slutsumman ${total}${rangeNote} innebär:`}
            </strong>{' '}
            {forGm && info.gmAction ? info.gmAction : info.impact}
          </p>
        </div>
      )}
    </div>
  )
}

export default Outcome
