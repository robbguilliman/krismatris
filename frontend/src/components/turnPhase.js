const MIN_ACTORS = 2

export const STEP_NAMES = [
  'Läget och kort',
  'Handlingar',
  'Motargument',
  'Avgörande',
  'Berättelse och karta',
  'Nästa drag',
]

// Räknar ut var i draget gruppen är och vad som ska göras nu. Ren funktion utan React.
// turnActions och turnCards är handlingarna och händelsekorten i det aktuella draget.
// needsIndicators är true när scenariot har indikatorer som inte har ändrats i draget.
// hasDeck, canDraw och hasMap: egna scenarier saknar kort och karta, och leken kan ta slut.
export function turnPhase(
  actors,
  turnActions,
  turnCards,
  { hasDeck = true, canDraw = hasDeck, hasMap = true, needsIndicators = false } = {},
) {
  const names = [...STEP_NAMES]
  if (!hasDeck) names[0] = 'Läget'
  if (!hasMap) names[4] = 'Berättelse'
  const phase = (step, instruction) => ({ step, names, instruction })

  const namesWhere = (test) =>
    actors
      .filter(test)
      .map((actor) => actor.name)
      .join(', ')
  // Aktörer som har minst en handling som uppfyller villkoret.
  const actorsWith = (test) =>
    namesWhere((actor) =>
      turnActions.some((action) => action.actor_id === actor.id && test(action)),
    )

  if (actors.length < MIN_ACTORS) return phase(1, 'Det behövs minst två aktörer.')

  if (turnActions.length === 0) {
    if (turnCards.length > 0) return phase(1, 'Läs händelsekortet. Lägg sedan första handlingen.')
    if (canDraw) {
      return phase(1, 'Läs läget och dra ett händelsekort om ni vill. Lägg sedan första handlingen.')
    }
    return phase(1, 'Läs läget. Lägg sedan första handlingen.')
  }

  const missing = namesWhere((actor) => !turnActions.some((action) => action.actor_id === actor.id))
  if (missing) return phase(2, `Väntar på handling från: ${missing}`)

  const nothingDecided = turnActions.every((action) => action.roll === null)
  // counter_count är motargumenten som spelarna har skrivit själva.
  const unopposed = (action) => !action.counter_arguments && !action.counter_count
  if (nothingDecided && turnActions.some(unopposed)) {
    return phase(3, 'Alla har lagt sina handlingar. Gå igenom motargumenten innan ni avgör.')
  }

  const pending = actorsWith((action) => action.roll === null)
  if (pending) return phase(4, `Kvar att avgöra: ${pending}`)

  // Appen vet inte vilka markörer som borde flyttas. Därför påminner texten bara om dem.
  const untold = actorsWith((action) => !action.narrative)
  if (untold) {
    const adjust = needsIndicators ? ' Justera indikatorerna.' : ''
    const move = hasMap ? '. Flytta markörerna som påverkades.' : ''
    return phase(5, `Alla handlingar är avgjorda. Berättelse saknas för: ${untold}${move || '.'}${adjust}`)
  }
  // Ibland påverkas inget, så det här är en påminnelse. Nästa drag går att klicka på ändå.
  if (needsIndicators) {
    return phase(
      5,
      'Alla berättelser är sparade. Justera indikatorerna om läget har påverkats, eller gå till nästa drag.',
    )
  }
  const check = hasMap ? 'Kontrollera att markörerna står rätt och gå' : 'Gå'
  return phase(6, `Alla handlingar är avgjorda. ${check} till nästa drag.`)
}

// Samma sak för ett helt scenario från API:et. Används av alla tre vyerna.
export function phaseOf(scenario) {
  const isCurrent = (turn) => turn === scenario.current_turn
  return turnPhase(
    scenario.actors,
    scenario.actions.filter((action) => isCurrent(action.turn)),
    scenario.cards.filter((card) => isCurrent(card.drawn_turn)),
    {
      hasDeck: scenario.cards.length > 0 || scenario.cards_left > 0,
      canDraw: scenario.cards_left > 0,
      hasMap: scenario.tokens.length > 0,
      needsIndicators:
        scenario.indicators.length > 0 &&
        !scenario.indicators.some(({ changes }) =>
          changes.some((change) => isCurrent(change.turn)),
        ),
    },
  )
}
