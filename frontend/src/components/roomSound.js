import { useEffect, useRef } from 'react'
import { getSoundPlace } from './soundSettings.js'
import {
  playCard,
  playDice,
  playDrop,
  playIntervention,
  playLock,
  playNewTurn,
  playOutcome,
  playReveal,
  playSubmitted,
} from './sounds.js'
import { isDecided, isRevealed, missingActors } from './turnPhase.js'

export const ROLL_TIME = 1000 // millisekunder som tärningarna rullar, se Outcome

const same = (a, b) => a.x === b.x && a.y === b.y && a.confirmed === b.confirmed

// Vad som ska höras när läget går från before till after: en funktion, eller null. Hände flera saker
// på en gång hörs bara den viktigaste. Ren jämförelse, inget spelas här.
export function soundFor(before, after) {
  const turn = after.current_turn
  if (turn > before.current_turn) return playNewTurn
  if (turn < before.current_turn) return null // omgången nollställdes

  const oldAction = (id) => before.actions.find((action) => action.id === id)
  const wasDecided = (id) => oldAction(id) !== undefined && isDecided(oldAction(id))
  const actions = after.actions.filter((action) => action.turn === turn)

  const decided = actions.findLast((action) => isDecided(action) && !wasDecided(action.id))
  if (decided) return () => playDecision(decided)

  const locked = actions.some(
    ({ id, announced }) => announced && !oldAction(id)?.announced && !wasDecided(id),
  )
  if (locked) return playLock

  if (isRevealed(after) && !isRevealed(before)) return playReveal

  const isWaiting = (scenario) =>
    missingActors(
      scenario.actors,
      scenario.actions.filter((action) => action.turn === turn),
      scenario.skipped_actor_ids,
    ).length > 0
  if (!isRevealed(after) && isWaiting(before) && !isWaiting(after)) return playSubmitted

  const isNew = (list, { id }) => !list.some((item) => item.id === id)
  if (after.cards.some((card) => isNew(before.cards, card))) return playCard

  // Spelledarvyn ser även dolda markörer. Inget ljud får avslöja dem för rummet.
  const oldToken = (id) => before.tokens.find((token) => token.id === id)
  const changed = after.tokens.filter(({ id, ...token }) => !oldToken(id) || !same(token, oldToken(id)))
  const hidden = changed.some((token) => !token.confirmed)
  if (!hidden && after.interventions.some((item) => isNew(before.interventions, item))) {
    return playIntervention
  }
  if (changed.some((token) => token.confirmed && oldToken(token.id)?.confirmed)) return playDrop
  return null
}

// Egna tärningar och beslut utan tärning ger bara utfallet. Returnerar timern, om det finns en.
function playDecision(action) {
  if (action.own_dice || action.forced_outcome !== null) return playOutcome(action.success)
  playDice()
  return setTimeout(() => playOutcome(action.success), ROLL_TIME)
}

// Spelar rummets ljud när scenario ändras, om ljudet ska spelas i den här vyn (view, se
// soundSettings.js). Det första läget ger inget ljud, så en omladdning är tyst.
export function useRoomSound(scenario, view) {
  const before = useRef(null)
  const timer = useRef(undefined)

  useEffect(() => {
    const sound = before.current && scenario && soundFor(before.current, scenario)
    before.current = scenario
    if (sound && getSoundPlace() === view) timer.current = sound()
  }, [scenario, view])

  useEffect(() => () => clearTimeout(timer.current), [])
}
