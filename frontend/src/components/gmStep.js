import {
  COUNTER,
  DECIDE,
  DONE,
  hasDecisions,
  isDecided,
  isRevealed,
  missingActors,
  namesOf,
  SITUATION,
  STEP_NAMES,
  WRITE,
} from './turnPhase.js'

// Stegen i spelledarvyn. Spelledaren går framåt med huvudknappen, och kan titta tillbaka.
export const isTurnDecided = (scenario, turnActions) =>
  turnActions.length > 0 &&
  turnActions.every(isDecided) &&
  missingActors(scenario.actors, turnActions, scenario.skipped_actor_ids).length === 0

// Steget som det sparade draget har nått. Till Läget och Klart går spelledaren själv.
export function reachedStep(scenario, turnActions) {
  if (turnActions.length === 0) return SITUATION
  if (!isRevealed(scenario) && !isTurnDecided(scenario, turnActions)) return WRITE
  return hasDecisions(turnActions) ? DECIDE : COUNTER
}

// Steget som gäller. chosen är det spelledaren har gått fram till. Att en spelare lämnar in från
// sin mobil flyttar inte spelledaren från Läget.
export function currentStep(scenario, turnActions, chosen) {
  const reached = reachedStep(scenario, turnActions)
  const step = reached >= COUNTER ? Math.max(chosen, reached) : Math.min(chosen, WRITE)
  return step === DONE && !isTurnDecided(scenario, turnActions) ? DECIDE : step
}

// Aktörerna som har något kvar att göra i steget: lämna in, eller få sin handling avgjord.
export function openActors(scenario, turnActions, step) {
  const missing = missingActors(scenario.actors, turnActions, scenario.skipped_actor_ids)
  if (step <= WRITE) return missing
  const isPending = (actor) =>
    turnActions.some((action) => action.actor_id === actor.id && !isDecided(action))
  return scenario.actors.filter((actor) => missing.includes(actor) || isPending(actor))
}

// Den första i open som kommer efter actorId, och sedan från början igen.
export function nextOpen(scenario, open, actorId) {
  const index = scenario.actors.findIndex((actor) => actor.id === actorId)
  const order = [...scenario.actors.slice(index + 1), ...scenario.actors.slice(0, index + 1)]
  return order.find((actor) => open.includes(actor))
}

// Vad huvudknappen gör när inget formulär använder den. run är vad som händer vid ett klick:
//   { step } gå till steget, { actor } visa aktören, { back }, { reveal }, { nextTurn },
//   { finish } fråga om spelet ska avslutas eller { closing } öppna Avslutningen
// skip är ett mindre val bredvid, för den som vill gå vidare utan att allt är klart.
// Med asButton visas det som en diskret knapp.
// step är steget som gäller, view steget som visas och shown aktören som visas.
export function mainChoice({
  scenario,
  turnActions,
  step,
  view,
  shown,
  waitForPlayers = false,
}) {
  if (scenario.status === 'finished') {
    return {
      status: 'Spelet är slut.',
      hint: 'Fortsätt i Avslutningen. Där kan ni också öppna omgången igen.',
      label: 'Till Avslutningen',
      run: { closing: true },
    }
  }
  if (view !== step) {
    return {
      status: `Ni tittar på steget ${STEP_NAMES[view - 1]}.`,
      hint: `Draget är på ${STEP_NAMES[step - 1]}.`,
      label: `Tillbaka till ${STEP_NAMES[step - 1]}`,
      run: { back: true },
    }
  }
  if (scenario.actors.length < 2) return { status: 'Det behövs minst två aktörer.' }

  const open = openActors(scenario, turnActions, step)
  const next = nextOpen(scenario, open, shown?.id)
  const toNext = next && { label: `Nästa: ${next.name}`, run: { actor: next.id } }

  if (step === SITUATION) {
    return {
      status: 'Läs upp läget för gruppen.',
      hint: scenario.cards_left > 0 ? 'Händelsekortet är frivilligt.' : '',
      label: 'Till handlingarna',
      run: { step: WRITE },
    }
  }

  if (step === WRITE) {
    if (!next) {
      return {
        status: 'Alla är klara.',
        hint: 'Nu visas handlingarna på projektorn, och ingen kan ändra sin.',
        label: 'Visa handlingarna för alla',
        run: { reveal: true },
      }
    }
    const total = scenario.actors.length
    // I flerskärmsläge föreslår huvudknappen bara nästa aktör som spelledaren själv styr.
    const nextGm = waitForPlayers
      ? nextOpen(
          scenario,
          open.filter((actor) => actor.gm_controlled),
          shown?.id,
        )
      : next
    let action = {}
    if (!waitForPlayers) action = toNext ?? {}
    else if (nextGm && nextGm !== shown) {
      action = { label: `Nästa: ${nextGm.name}`, run: { actor: nextGm.id } }
    }
    return {
      status: `${total - open.length} av ${total} har lämnat in.`,
      hint: `Väntar på: ${namesOf(open)}`,
      ...action,
      skip: turnActions.length > 0 && { label: 'Visa handlingarna ändå', run: { reveal: true } },
    }
  }

  const endTurn = { label: 'Avsluta draget ändå', run: { nextTurn: true } }
  if (step === COUNTER) {
    return {
      status: 'Vad talar emot?',
      hint: 'Gå igenom en handling i taget. De andra säger vad som talar emot.',
      label: 'Börja avgöra',
      run: { step: DECIDE },
      skip: endTurn,
    }
  }

  if (step === DECIDE) {
    const onward = toNext ?? { label: 'Sammanfatta draget', run: { step: DONE } }
    // Handlingen som visas är avgjord men saknar berättelse. Då har formuläret huvudknappen.
    const untold =
      !open.includes(shown) &&
      turnActions.some((action) => action.actor_id === shown?.id && !action.narrative)
    return {
      status: next ? `Kvar att avgöra: ${namesOf(open)}` : 'Alla handlingar är avgjorda.',
      hint: 'Flytta markörer och ändra läget om något har påverkats.',
      ...onward,
      skip: untold ? { label: 'Hoppa över berättelsen', run: onward.run } : next && endTurn,
    }
  }

  return {
    status: `Drag ${scenario.current_turn} är klart.`,
    hint: 'Utfallet är det nya läget.',
    label: `Starta drag ${scenario.current_turn + 1}`,
    run: { nextTurn: true },
    skip: { label: 'Avsluta spelet', run: { finish: true }, asButton: true },
  }
}
