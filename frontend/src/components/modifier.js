import { formatModifier } from './cardEffect.js'

// Samma regler som i backend/game_logic.py. Här används de bara för att visa uträkningen
// i förväg. Det är servern som räknar när handlingen avgörs.
const MAX_MODIFIER = 3
export const SUCCESS_THRESHOLD = 7

const limit = (value) => Math.max(-MAX_MODIFIER, Math.min(MAX_MODIFIER, value))
const sumOf = (capabilities) => capabilities.reduce((sum, card) => sum + card.value, 0)

// Allt summeras först och begränsas en enda gång.
// gm är spelledarens justering, coordination är +1 vid godkänd ömsesidig samordning.
export function totalModifier(argument, card, capabilitySum, gm = 0, coordination = 0) {
  const uncapped = argument + card + capabilitySum + gm + coordination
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
export function pickCapabilities(argument, cardEffect, hand, chosenIds, gm = 0, coordination = 0) {
  const base = argument + cardEffect + gm + coordination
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

// 'Argument +5 · Kort −2 · Samordning +1 · Nätägare +1 = +5, begränsas till +3'
// Delar som är 0 visas inte. Är alla 0 blir det bara '+0'.
export function describeModifier(argument, card, capabilities, gm = 0, coordination = 0) {
  const { uncapped, total } = totalModifier(argument, card, sumOf(capabilities), gm, coordination)
  const parts = [
    { name: 'Argument', value: argument },
    { name: 'Kort', value: card },
    { name: 'Samordning', value: coordination },
    ...capabilities,
    { name: 'Spelledaren', value: gm },
  ]
    .filter(({ value }) => value !== 0)
    .map(({ name, value }) => `${name} ${formatModifier(value)}`)
  if (parts.length === 0) return formatModifier(0)

  const capped = uncapped === total ? '' : `, begränsas till ${formatModifier(total)}`
  return `${parts.join(' · ')} = ${formatModifier(uncapped)}${capped}`
}

// agy: Fem nivåer för graderat utfall i fullt läge. Speglar outcome_grade i backend/game_logic.py.
// Påverkar aldrig slaget eller modifieraren — visar bara vad som beskrivs och justeras efter slaget.
export const OUTCOME_GRADES = [
  {
    id: 'strong_success',
    minTotal: 10,
    maxTotal: null,
    range: '10+',
    label: 'Klar framgång',
    short: 'Klar framgång',
    stamp: 'KLAR FRAMGÅNG',
    success: true,
    hint: 'Lyckas fullt ut med extra fördel.',
    impact:
      'Lyckad (kan skapa faktum). Handlingen lyckas fullt ut med extra fördel eller starkare effekt som spelledaren beskriver.',
    gmAction:
      'Skriv i textfältet Vad hände? nedan hur det lyckades extra väl (t.ex. snabbare resultat eller extra övertag). Öppna gärna Fakta – vad blev sant? och Indikatorer – påverkan på läget om läget förbättrades tydligt.',
    style: 'border-emerald-400 bg-emerald-500/15 text-emerald-300',
    badge: 'border-emerald-500/60 bg-emerald-500/10 text-emerald-300',
    activeBadge: 'border-emerald-400 bg-emerald-500/25 text-emerald-200 ring-2 ring-emerald-400/70',
  },
  {
    id: 'success',
    minTotal: 8,
    maxTotal: 9,
    range: '8–9',
    label: 'Lyckad',
    short: 'Lyckad',
    stamp: 'LYCKAD',
    success: true,
    hint: 'Lyckas enligt plan.',
    impact: 'Lyckad (kan skapa faktum). Handlingen går igenom enligt plan utan extra bieffekt.',
    gmAction:
      'Skriv i textfältet Vad hände? nedan att handlingen gick igenom enligt plan. Öppna Fakta – vad blev sant? om något nytt blev sant.',
    style: 'border-green-500 bg-green-500/10 text-green-400',
    badge: 'border-green-500/50 bg-green-500/10 text-green-400',
    activeBadge: 'border-green-400 bg-green-500/25 text-green-200 ring-2 ring-green-400/70',
  },
  {
    id: 'partial_success',
    minTotal: 7,
    maxTotal: 7,
    range: '7',
    label: 'Lyckad med förbehåll',
    short: 'Med förbehåll',
    stamp: 'LYCKAD MED FÖRBEHÅLL',
    success: true,
    hint: 'Lyckas, men med kostnad eller bieffekt.',
    impact:
      'Lyckad (kan skapa faktum), men med en kostnad, försening eller bieffekt som spelledaren beskriver.',
    gmAction:
      'Skriv i textfältet Vad hände? nedan att målet nåddes, men beskriv också en kostnad, försening eller bieffekt. Öppna Fakta – vad blev sant? och justera vid behov under Indikatorer – påverkan på läget.',
    style: 'border-amber-400 bg-amber-500/15 text-amber-300',
    badge: 'border-amber-400/60 bg-amber-500/10 text-amber-300',
    activeBadge: 'border-amber-300 bg-amber-500/25 text-amber-200 ring-2 ring-amber-300/70',
  },
  {
    id: 'failure',
    minTotal: 5,
    maxTotal: 6,
    range: '5–6',
    label: 'Misslyckad',
    short: 'Misslyckad',
    stamp: 'MISSLYCKAD',
    success: false,
    hint: 'Uppnår inte målet.',
    impact: 'Misslyckad (skapar inget faktum). Försöket når inte fram, utan något extra bakslag.',
    gmAction:
      'Skriv i textfältet Vad hände? nedan varför försöket inte nådde fram. Inget extra bakslag behöver läggas till.',
    style: 'border-red-500 bg-red-500/10 text-red-400',
    badge: 'border-red-500/50 bg-red-500/10 text-red-400',
    activeBadge: 'border-red-400 bg-red-500/25 text-red-200 ring-2 ring-red-400/70',
  },
  {
    id: 'setback',
    minTotal: null,
    maxTotal: 4,
    range: '≤ 4',
    label: 'Bakslag',
    short: 'Bakslag',
    stamp: 'BAKSLAG',
    success: false,
    hint: 'Misslyckas med negativ följd.',
    impact:
      'Misslyckad (skapar inget faktum) och ger en negativ följd – till exempel sänkt indikator, skada eller en ny fördel för motparten.',
    gmAction:
      'Beskriv den negativa följden i textfältet Vad hände? nedan (t.ex. skada, försening eller fördel för motparten). Öppna gärna Indikatorer – påverkan på läget nedan för att sänka en mätare (t.ex. förtroende), eller lägg till ett allmänt faktum via Fakta → Ändra till höger.',
    style: 'border-red-400 bg-red-600/20 text-red-300',
    badge: 'border-red-400/70 bg-red-600/15 text-red-300',
    activeBadge: 'border-red-300 bg-red-600/30 text-red-100 ring-2 ring-red-400/80',
  },
]

const BINARY_OUTCOMES = {
  true: {
    id: 'success',
    label: 'Lyckad',
    stamp: 'LYCKAD',
    success: true,
    hint: '',
    style: 'border-green-500 bg-green-500/10 text-green-400',
  },
  false: {
    id: 'failure',
    label: 'Misslyckad',
    stamp: 'MISSLYCKAD',
    success: false,
    hint: '',
    style: 'border-red-500 bg-red-500/10 text-red-400',
  },
}

// Graden för en given slutsumma (2T6 + modifierare).
export function gradeForTotal(total) {
  if (total >= 10) return OUTCOME_GRADES[0]
  if (total >= 8) return OUTCOME_GRADES[1]
  if (total === SUCCESS_THRESHOLD) return OUTCOME_GRADES[2]
  if (total >= 5) return OUTCOME_GRADES[3]
  return OUTCOME_GRADES[4]
}

// Utfallsinformation för en avgjord handling. Utan gradering eller vid spelledarbeslut visas bara
// Lyckad eller Misslyckad.
export function outcomeInfo(action, graded = false) {
  if (graded && action.forced_outcome === null && action.roll !== null) {
    return gradeForTotal(action.roll + (action.modifier ?? 0))
  }
  return BINARY_OUTCOMES[Boolean(action.success)]
}

// Vilka tärningssummor (2–12) som ger respektive nivå med en viss modifierare.
export function diceTargetForGrade(grade, modifier) {
  const low = grade.minTotal === null ? 2 : Math.max(2, grade.minTotal - modifier)
  const high = grade.maxTotal === null ? 12 : Math.min(12, grade.maxTotal - modifier)
  if (low > high) return '–'
  if (low === high) return String(low)
  return `${low}–${high}`
}
