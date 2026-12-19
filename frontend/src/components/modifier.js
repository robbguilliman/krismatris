import { formatModifier } from './cardEffect.js'

// Samma regler som i backend/game_logic.py. Här används de bara för att visa uträkningen
// i förväg. Det är servern som räknar när handlingen avgörs.
const MAX_MODIFIER = 3
export const SUCCESS_THRESHOLD = 7

const limit = (value) => Math.max(-MAX_MODIFIER, Math.min(MAX_MODIFIER, value))
const sumOf = (capabilities) => capabilities.reduce((sum, card) => sum + card.value, 0)

// Allt summeras först och begränsas en enda gång.
// gm är spelledarens justering.
export function totalModifier(argument, card, capabilitySum, gm = 0) {
  const uncapped = argument + card + capabilitySum + gm
  return { uncapped, total: limit(uncapped) }
}

// Varför kortet inte kan läggas till de valda korten, eller tom text om det går.
// Servern nekar kort som inte ändrar slutsumman, så alla valda kort måste behövas.
function blockedReason(base, selected, candidate) {
  if (base + sumOf(selected) >= MAX_MODIFIER) return 'Ingen effekt just nu – summan är redan +3'
  const uncapped = base + sumOf(selected) + candidate.value
  const redundant = selected.find((card) => uncapped - card.value >= MAX_MODIFIER)
  return redundant ? `${redundant.name} skulle bli onödigt. Välj bort det först` : ''
}

// Avgör vilka av aktörens kort som räknas. chosenIds är korten i den ordning de valdes:
// det som valdes först gäller om två krockar.
//   selected: korten som är påslagna
//   counted:  korten som räknas och förbrukas
//   blocked:  kortets id -> varför det är avstängt
export function pickCapabilities(argument, cardEffect, hand, chosenIds, gm = 0) {
  const base = argument + cardEffect + gm
  const blocked = {}

  // Så långt under -3 att inte ens alla kort tillsammans lyfter summan.
  if (base + sumOf(hand) <= -MAX_MODIFIER) {
    for (const card of hand) blocked[card.id] = 'Ingen effekt just nu – summan är −3 ändå'
    return { selected: [], counted: [], blocked }
  }

  const selected = []
  for (const id of chosenIds) {
    const card = hand.find((item) => item.id === id)
    if (!card) continue // kortet är förbrukat
    const reason = blockedReason(base, selected, card)
    if (reason) blocked[id] = reason
    else selected.push(card)
  }
  for (const card of hand) {
    if (chosenIds.includes(card.id)) continue
    const reason = blockedReason(base, selected, card)
    if (reason) blocked[card.id] = reason
  }

  // Under -3 kan det behövas flera kort innan summan ändras. Till dess räknas inget av dem.
  const counted = base + sumOf(selected) > -MAX_MODIFIER ? selected : []
  return { selected, counted, blocked }
}

// Utan tärning finns ingen summa att påverka. Då räknas alla kort som är valda.
export function pickFreely(hand, chosenIds) {
  const selected = hand.filter((card) => chosenIds.includes(card.id))
  return { selected, counted: selected, blocked: {} }
}

// 'Argument +5 · Kort −2 · Nätägare +1 = +4, begränsas till +3'
// Delar som är 0 visas inte. Är alla 0 blir det bara '+0'.
export function describeModifier(argument, card, capabilities, gm = 0) {
  const { uncapped, total } = totalModifier(argument, card, sumOf(capabilities), gm)
  const parts = [
    { name: 'Argument', value: argument },
    { name: 'Kort', value: card },
    ...capabilities,
    { name: 'Spelledaren', value: gm },
  ]
    .filter(({ value }) => value !== 0)
    .map(({ name, value }) => `${name} ${formatModifier(value)}`)
  if (parts.length === 0) return formatModifier(0)

  const capped = uncapped === total ? '' : `, begränsas till ${formatModifier(total)}`
  return `${parts.join(' · ')} = ${formatModifier(uncapped)}${capped}`
}
