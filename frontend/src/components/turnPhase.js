const MIN_ACTORS = 2

// Stegen i ett drag, lika för spelledaren, spelarna och projektorn.
export const STEP_NAMES = ['Läget', 'Handlingar', 'Motargument', 'Avgör', 'Klart']
export const SITUATION = 1
export const WRITE = 2
export const COUNTER = 3
export const DECIDE = 4
export const DONE = 5

export const isDecided = (action) => action.success !== null

// Avgörandet har börjat när en handling är avgjord, eller när siffran för egna tärningar visas.
export const hasDecisions = (turnActions) =>
  turnActions.some((action) => isDecided(action) || action.announced)

// Räknar ut var i draget gruppen är och vad som ska göras nu. Ren funktion utan React.
// turnActions och turnCards är handlingarna och händelsekorten i det aktuella draget.
// needsIndicators är true när scenariot har indikatorer som inte har ändrats i draget.
// revealed är true när spelledaren har visat dragets handlingar för alla.
// skippedIds är aktörer utan handling som spelledaren har gått vidare utan.
// canDraw och hasMap: egna scenarier saknar kort och karta, och leken kan ta slut.
// ownMap är true när gruppen spelar på en egen karta i rummet.
export function turnPhase(
  actors,
  turnActions,
  turnCards,
  {
    revealed = false,
    skippedIds = [],
    canDraw = true,
    hasMap = true,
    ownMap = false,
    needsIndicators = false,
  } = {},
) {
  const phase = (step, instruction) => ({ step, instruction })

  // Aktörer som har minst en handling som uppfyller villkoret.
  const actorsWith = (test) =>
    namesOf(
      actors.filter((actor) =>
        turnActions.some((action) => action.actor_id === actor.id && test(action)),
      ),
    )

  if (actors.length < MIN_ACTORS) return phase(SITUATION, 'Det behövs minst två aktörer.')

  if (turnActions.length === 0) {
    if (turnCards.length > 0) {
      return phase(SITUATION, 'Läs händelsekortet. Lägg sedan första handlingen.')
    }
    if (canDraw) {
      return phase(
        SITUATION,
        'Läs läget och dra ett händelsekort om ni vill. Lägg sedan första handlingen.',
      )
    }
    return phase(SITUATION, 'Läs läget. Lägg sedan första handlingen.')
  }

  const missing = missingActors(actors, turnActions, skippedIds)
  if (missing.length > 0) return phase(WRITE, `Väntar på handling från: ${namesOf(missing)}`)

  const pending = actorsWith((action) => !isDecided(action))
  // Spelledaren kan ha avgjort allt utan att visa handlingarna först.
  if (!revealed && pending) {
    return phase(WRITE, 'Alla har lämnat in. Spelledaren visar snart handlingarna.')
  }
  if (!hasDecisions(turnActions)) {
    return phase(COUNTER, 'Gå igenom handlingarna. Vad talar emot?')
  }
  if (pending) return phase(DECIDE, `Kvar att avgöra: ${pending}`)

  // Appen vet inte vilka markörer som borde flyttas. Därför påminner texten bara om dem.
  const untold = actorsWith((action) => !action.narrative)
  if (untold) {
    const adjust = needsIndicators ? ' Justera indikatorerna.' : ''
    let move = ''
    if (hasMap) move = ' Flytta markörerna som påverkades.'
    else if (ownMap) move = ' Flytta pjäserna på er egen karta.'
    return phase(
      DECIDE,
      `Alla handlingar är avgjorda. Berättelse saknas för: ${untold}.${move}${adjust}`,
    )
  }
  // Ibland påverkas inget, så det här är en påminnelse. Det går att starta nästa drag ändå.
  if (needsIndicators) {
    return phase(
      DONE,
      'Alla berättelser är sparade. Justera indikatorerna om läget har påverkats, eller gå till nästa drag.',
    )
  }
  const check = hasMap ? 'Kontrollera att markörerna står rätt och gå' : 'Gå'
  return phase(DONE, `Alla handlingar är avgjorda. ${check} till nästa drag.`)
}

export const namesOf = (actors) => actors.map(({ name }) => name).join(', ')

// Aktörer som spelledaren styr har ingen egen skärm.
export const hasPlayers = (scenario) => scenario.actors.some((actor) => !actor.gm_controlled)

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
    actions.some((action) => action.actor_id === actor.id && !isDecided(action)),
  )
  const missing = missingActors(scenario.actors, actions, scenario.skipped_actor_ids)
  let line = `lägg era handlingar (${countReady(scenario.actors, actions)} av ${scenario.actors.length} klara)`
  if (phase.step === WRITE && missing.length === 0) {
    line = 'alla är klara. Spelledaren visar snart handlingarna'
  }
  if (phase.step === COUNTER) line = 'säg emot varandras handlingar'
  if (phase.step === DECIDE) {
    if (pending.length === 0) line = 'spelledaren berättar vad som hände'
    else if (pending.length === 1) line = `${genitive(pending[0].name)} handling avgörs`
    else line = `handlingarna avgörs en i taget. Kvar: ${namesOf(pending)}`
  }
  if (phase.step === DONE) line = 'draget är klart'
  return `Drag ${scenario.current_turn} – ${line}`
}

// Kraftbolaget blir Kraftbolagets. Slutar namnet på s, x eller z ändras det inte.
const genitive = (name) => (/[sxz]$/i.test(name) ? name : `${name}s`)

// Vad spelaren själv ska göra nu, som en enda rad. me är spelarens aktör.
// readOnly är true i lagmedlemmens läsvy (#/lag).
export function playerTask(scenario, me, { readOnly = false } = {}) {
  if (scenario.status === 'finished') {
    if (scenario.goals_revealed) return 'Spelet är avslutat.'
    return readOnly
      ? 'Spelet är avslutat. Prata ihop er – er skrivare svarar på tre frågor om det.'
      : 'Spelet är avslutat. Svara på tre frågor om det.'
  }
  const actions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  if (!isRevealed(scenario)) {
    if (!actions.some((action) => action.actor_id === me.id)) {
      return readOnly
        ? 'Prata ihop er i laget. Er skrivare lämnar in handlingen.'
        : 'Skriv din handling och lämna in den.'
    }
    const waiting = missingActors(scenario.actors, actions, scenario.skipped_actor_ids).length
    if (waiting > 0) {
      return readOnly
        ? `Lagets handling är inlämnad. Väntar på ${waiting} till.`
        : `Din handling är inlämnad. Väntar på ${waiting} till.`
    }
    return 'Alla har lämnat in. Spelledaren visar snart handlingarna.'
  }
  const pending = actions.filter((action) => action.success === null)
  if (pending.some((action) => action.actor_id !== me.id)) {
    return readOnly
      ? 'Läs de andras handlingar. Ta upp motargument i rummet eller via er skrivare.'
      : 'Läs de andras handlingar och skriv motargument.'
  }
  if (pending.length > 0) {
    return readOnly ? 'Spelledaren avgör lagets handling.' : 'Spelledaren avgör din handling.'
  }
  return 'Draget är avgjort. Vänta på nästa drag.'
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
