const MIN_ACTORS = 2

export const STEP_NAMES = [
  'Läget och kort',
  'Handlingar',
  'Avslöja',
  'Motargument',
  'Avgörande',
  'Berättelse och karta',
  'Nästa drag',
]

// Räknar ut var i draget gruppen är och vad som ska göras nu. Ren funktion utan React.
// turnActions och turnCards är handlingarna och händelsekorten i det aktuella draget.
// needsIndicators är true när scenariot har indikatorer som inte har ändrats i draget.
// revealed är true när spelledaren har avslöjat dragets handlingar.
// skippedIds är aktörer utan handling som spelledaren har gått vidare utan.
// hasDeck, canDraw och hasMap: egna scenarier saknar kort och karta, och leken kan ta slut.
// ownMap är true när gruppen spelar på en egen karta i rummet.
export function turnPhase(
  actors,
  turnActions,
  turnCards,
  {
    revealed = false,
    skippedIds = [],
    hasDeck = true,
    canDraw = hasDeck,
    hasMap = true,
    ownMap = false,
    needsIndicators = false,
  } = {},
) {
  const names = [...STEP_NAMES]
  if (!hasDeck) names[0] = 'Läget'
  if (!hasMap && !ownMap) names[5] = 'Berättelse'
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

  const missing = missingActors(actors, turnActions, skippedIds)
    .map((actor) => actor.name)
    .join(', ')
  if (missing) return phase(2, `Väntar på handling från: ${missing}`)

  const pending = actorsWith((action) => action.success === null)
  // Spelledaren kan ha avgjort allt utan att avslöja draget först.
  if (!revealed && pending) {
    return phase(3, 'Alla har lämnat in. Spelledaren avslöjar handlingarna.')
  }

  const nothingDecided = turnActions.every((action) => action.success === null)
  // counter_count är motargumenten som spelarna har skrivit själva.
  const unopposed = (action) => !action.counter_arguments && !action.counter_count
  if (nothingDecided && turnActions.some(unopposed)) {
    return phase(4, 'Handlingarna är avslöjade. Gå igenom motargumenten innan ni avgör.')
  }

  if (pending) return phase(5, `Kvar att avgöra: ${pending}`)

  // Appen vet inte vilka markörer som borde flyttas. Därför påminner texten bara om dem.
  const untold = actorsWith((action) => !action.narrative)
  if (untold) {
    const adjust = needsIndicators ? ' Justera indikatorerna.' : ''
    let move = ''
    if (hasMap) move = ' Flytta markörerna som påverkades.'
    else if (ownMap) move = ' Flytta pjäserna på er egen karta.'
    return phase(6, `Alla handlingar är avgjorda. Berättelse saknas för: ${untold}.${move}${adjust}`)
  }
  // Ibland påverkas inget, så det här är en påminnelse. Nästa drag går att klicka på ändå.
  if (needsIndicators) {
    return phase(
      6,
      'Alla berättelser är sparade. Justera indikatorerna om läget har påverkats, eller gå till nästa drag.',
    )
  }
  const check = hasMap ? 'Kontrollera att markörerna står rätt och gå' : 'Gå'
  return phase(7, `Alla handlingar är avgjorda. ${check} till nästa drag.`)
}

// Samma regel som i backend (is_revealed).
export const isRevealed = (scenario) => scenario.revealed_turn >= scenario.current_turn

// Hur många aktörer som har lagt minst en handling.
export const countReady = (actors, turnActions) =>
  actors.filter((actor) => turnActions.some((action) => action.actor_id === actor.id)).length

// Aktörerna som draget väntar på.
export const missingActors = (actors, turnActions, skippedIds = []) =>
  actors.filter(
    (actor) =>
      !skippedIds.includes(actor.id) &&
      !turnActions.some((action) => action.actor_id === actor.id),
  )

// En enda rad om draget. phase kommer från turnPhase.
function turnLine(scenario, phase) {
  const actions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  const pending = scenario.actors.filter((actor) =>
    actions.some((action) => action.actor_id === actor.id && action.success === null),
  )
  const lines = {
    3: 'alla är klara. Spelledaren visar handlingarna',
    4: 'säg emot varandras handlingar',
    5:
      pending.length === 1
        ? `${genitive(pending[0].name)} handling avgörs`
        : `handlingarna avgörs en i taget. Kvar: ${pending.map(({ name }) => name).join(', ')}`,
    6: 'spelledaren berättar vad som hände',
    7: 'draget är klart',
  }
  const ready = `lägg era handlingar (${countReady(scenario.actors, actions)} av ${scenario.actors.length} klara)`
  return `Drag ${scenario.current_turn} – ${lines[phase.step] ?? ready}`
}

// Kraftbolaget blir Kraftbolagets. Slutar namnet på s, x eller z ändras det inte.
const genitive = (name) => (/[sxz]$/i.test(name) ? name : `${name}s`)

// Vad spelaren själv ska göra nu, som en enda rad. me är spelarens aktör.
export function playerTask(scenario, me) {
  if (scenario.status === 'finished') return 'Spelet är avslutat.'
  const actions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  if (!isRevealed(scenario)) {
    if (!actions.some((action) => action.actor_id === me.id)) {
      return 'Skriv din handling och lämna in den.'
    }
    const waiting = missingActors(scenario.actors, actions, scenario.skipped_actor_ids).length
    return waiting > 0
      ? `Din handling är inlämnad. Väntar på ${waiting} till.`
      : 'Alla har lämnat in. Spelledaren visar snart handlingarna.'
  }
  const pending = actions.filter((action) => action.success === null)
  if (pending.some((action) => action.actor_id !== me.id)) {
    return 'Läs de andras handlingar och skriv motargument.'
  }
  return pending.length > 0
    ? 'Spelledaren avgör din handling.'
    : 'Draget är avgjort. Vänta på nästa drag.'
}

// Samma sak för ett helt scenario från API:et. Används av alla tre vyerna. line är raden som visas
// när stegraden är avslagen.
export function phaseOf(scenario) {
  const isCurrent = (turn) => turn === scenario.current_turn
  const phase = turnPhase(
    scenario.actors,
    scenario.actions.filter((action) => isCurrent(action.turn)),
    scenario.cards.filter((card) => isCurrent(card.drawn_turn)),
    {
      revealed: isRevealed(scenario),
      skippedIds: scenario.skipped_actor_ids,
      hasDeck: scenario.cards.length > 0 || scenario.cards_left > 0,
      canDraw: scenario.cards_left > 0,
      hasMap: scenario.has_map,
      ownMap: !scenario.has_map && scenario.zones.length > 0,
      needsIndicators:
        scenario.indicators.length > 0 &&
        !scenario.indicators.some(({ changes }) =>
          changes.some((change) => isCurrent(change.turn)),
        ),
    },
  )
  return { ...phase, line: turnLine(scenario, phase) }
}
