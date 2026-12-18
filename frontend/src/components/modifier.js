import { formatModifier } from './cardEffect.js'

// Samma regler som i backend/game_logic.py. Här används de bara för att visa uträkningen
// i förväg. Det är servern som räknar när handlingen avgörs.
const MAX_MODIFIER = 3
export const SUCCESS_THRESHOLD = 7

const limit = (value) => Math.max(-MAX_MODIFIER, Math.min(MAX_MODIFIER, value))

export function totalModifier(argument, card, ability) {
  const uncapped = argument + card + ability
  return { argument, card, ability, uncapped, total: limit(uncapped) }
}

// Varför förmågan inte kan ge effekt, eller tom text om den kan det.
export function abilityBlockedReason(argument, card) {
  const sum = argument + card
  if (limit(sum + 1) !== limit(sum)) return ''
  return sum > 0
    ? 'Ingen effekt just nu – summan är redan +3'
    : 'Ingen effekt just nu – summan är −3 även med förmågan'
}

// 'Argument +5 · Kort −2 · Förmåga +1 = +4, begränsas till +3'
export function describeModifier({ argument, card, ability, uncapped, total }) {
  const parts = [
    `Argument ${formatModifier(argument)}`,
    `Kort ${formatModifier(card)}`,
    `Förmåga ${formatModifier(ability)}`,
  ].join(' · ')
  const capped = uncapped === total ? '' : `, begränsas till ${formatModifier(total)}`
  return `${parts} = ${formatModifier(uncapped)}${capped}`
}
