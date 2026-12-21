// AI-hjälpen i Nytt scenario: vad som skickas, och hur svaret läggs in i utkastet.
//
// Varje svar läggs in med take. Det byter bara det som var tomt, eller det som spelledaren bad om att
// göra om, och aldrig något som har ändrats medan AI:n svarade. now är utkastet just nu, before är
// utkastet när frågan skickades. redo är null, eller { comment } när något ska göras om.
import {
  capitalize,
  chosenActors,
  placeTokens,
  toCapability,
  usedZones,
  zonesOf,
} from './setupDraft.js'
import { formatModifier } from './cardEffect.js'

// Delarna i steg 4. id är som DetailPart i backend, och fields är fälten i utkastet.
export const DETAIL_PARTS = [
  { id: 'event_cards', name: 'Händelsekort', fields: ['cards'] },
  { id: 'indicators', name: 'Indikatorer', fields: ['indicators'] },
  { id: 'start_facts', name: 'Startfakta', fields: ['facts'] },
  { id: 'tokens', name: 'Markörer på kartan', fields: ['tokens'] },
  {
    id: 'ai_material',
    name: 'Underlag och kriterier till AI-rådgivaren',
    fields: ['aiBackground', 'aiCriteria'],
  },
]

const hasText = (row) =>
  typeof row === 'string'
    ? row.trim() !== ''
    : [row.title, row.text, row.name, row.description, row.label].some((text) => text?.trim())

// En text utan innehåll, eller en lista där ingen rad har någon text.
const isBlank = (value) =>
  typeof value === 'string' ? !value.trim() : !value.some((row) => hasText(row))

const take = (now, before, made, redo) =>
  now === before && !isBlank(made) && (redo || isBlank(before)) ? made : now

// --- Vad som finns kvar att göra ---

const ACTOR_TEXTS = ['name', 'goal', 'secret_goal']

export const canSuggestScenario = (draft) =>
  [draft.title, draft.background, draft.question, draft.timeScale].some(isBlank)

export const canSuggestActors = (draft) =>
  !draft.actorCount ||
  chosenActors(draft).some((actor) =>
    [...ACTOR_TEXTS, 'capabilities'].some((field) => isBlank(actor[field])),
  )

// Om det finns något att göra om bland aktörerna.
export const hasActors = (draft) =>
  chosenActors(draft).some((actor) =>
    [...ACTOR_TEXTS, 'capabilities'].some((field) => !isBlank(actor[field])),
  )

// En zon är spelledarens egen om namnet är ändrat eller om det står vad den stöder.
const isOwnZone = ({ name, place, supports }) =>
  name.trim() !== capitalize(place) || supports.trim() !== ''

// Samma regel som is_map_complete i backend.
export const canSuggestMap = ({ map, mapChosen, zones, customMap }) =>
  !customMap &&
  (!mapChosen ||
    (map !== null &&
      zones.some((zone) => zone.name.trim() && !(isOwnZone(zone) && zone.supports.trim()))))

// Om kartan eller zonerna går att göra om. En egen karta byts aldrig, bara dess zoner.
export const canRedoMap = (draft) =>
  !draft.customMap &&
  draft.mapChosen &&
  (draft.mapByAi || draft.zones.some((zone) => zone.name.trim()))

export const partsOf = (draft) =>
  DETAIL_PARTS.filter(
    ({ id }) => id !== 'tokens' || (draft.map !== null && !(draft.customMap && draft.mapOverlay === 'none')),
  )

// Delarna i steg 4 där något fält är tomt.
export const blankParts = (draft) =>
  partsOf(draft)
    .filter(({ fields }) => fields.some((field) => isBlank(draft[field])))
    .map(({ id }) => id)

export const filledParts = (draft) =>
  partsOf(draft)
    .filter(({ fields }) => fields.some((field) => !isBlank(draft[field])))
    .map(({ id }) => id)

// --- Det som skickas ---

// own = false säger att AI:n får byta namnet på zonen.
const toZone = (zone, own = isOwnZone(zone)) => ({
  slot: zone.slot,
  name: zone.name,
  supports: zone.supports,
  own,
})

const toAiDraft = (draft, redo, previous) => ({
  model: draft.aiModel,
  theme: draft.theme,
  title: draft.title,
  background: draft.background,
  question: draft.question,
  time_scale: draft.timeScale,
  mode: draft.mode,
  map_template: draft.map?.id ?? null,
  map_chosen: draft.mapChosen,
  zones: draft.zones.filter((zone) => zone.name.trim()).map((zone) => toZone(zone)),
  actors: chosenActors(draft).map((actor) => ({
    name: actor.name,
    goal: actor.goal,
    secret_goal: actor.secret_goal,
    color: actor.color,
    capabilities: actor.capabilities.filter((card) => card.name.trim()).map(toCapability),
    start: actor.start,
  })),
  redo: redo && { previous: previous.slice(0, 30_000), comment: redo.comment },
})

export function scenarioRequest(draft, redo) {
  const { title, background, question, timeScale } = draft
  return {
    ...toAiDraft(draft, redo, [title, background, question, timeScale].filter(Boolean).join('\n\n')),
    ...(redo && { title: '', background: '', question: '', time_scale: '' }),
    part: 'scenario',
  }
}

// De dolda målen är inte med i det gamla förslaget, för alla ser zonerna.
export function mapRequest(draft, redo) {
  const zones = draft.zones.filter((zone) => zone.name.trim())
  const previous = [
    draft.map && `Karta: ${draft.map.name}`,
    ...zones.map((zone) => `${zone.place}: ${zone.name}. Stöder: ${zone.supports}`),
  ]
  const request = toAiDraft(draft, redo, previous.filter(Boolean).join('\n'))
  if (!redo) return request
  if (draft.mapByAi) return { ...request, map_template: null, map_chosen: false, zones: [] }
  return { ...request, zones: zones.map((zone) => toZone({ ...zone, supports: '' }, false)) }
}

export function actorsRequest(draft, redo) {
  const describe = (actor) =>
    [
      `Namn: ${actor.name}`,
      `Mål: ${actor.goal}`,
      `Dolt mål: ${actor.secret_goal}`,
      ...actor.capabilities.map((card) => `Förmågekort: ${card.name}. ${card.text}`),
    ].join('\n')
  const request = toAiDraft(draft, redo, chosenActors(draft).map(describe).join('\n\n'))
  if (redo) {
    request.actors = request.actors.map((actor) => ({
      ...actor,
      name: '',
      goal: '',
      secret_goal: '',
      capabilities: [],
    }))
  }
  return { ...request, part: 'actors' }
}

const describeRow = (row) => {
  if (typeof row === 'string') return row
  const { title, name, label, text, description, modifier } = row
  const effect = modifier ? ` (${formatModifier(modifier)})` : ''
  return `${[title ?? name ?? label, text ?? description].filter(Boolean).join('. ')}${effect}`
}

// Detaljerna som finns skickas med, så att de nya stämmer med dem. Halvskrivna rader hoppas över.
export function detailsRequest(draft, parts, redo) {
  const redone = redo ? DETAIL_PARTS.filter(({ id }) => parts.includes(id)) : []
  const previous = redone.flatMap(({ name, fields }) => [
    `${name}:`,
    ...fields.flatMap((field) => draft[field]).map(describeRow),
  ])
  const isGone = (field) => redone.some(({ fields }) => fields.includes(field))
  const nameOf = (index) => (index === null ? null : draft.actors[index].name.trim())
  const isWhole = (row, fields) =>
    fields.every((field) => row[field].trim()) &&
    (row.actor === undefined || row.actor === null || row.actor < draft.actorCount)

  const details = {
    event_cards: isGone('cards')
      ? []
      : draft.cards
          .filter((card) => isWhole(card, ['title', 'text']))
          .map((card) => ({ ...card, actor: nameOf(card.actor) })),
    indicators: isGone('indicators')
      ? []
      : draft.indicators
          .filter((item) => isWhole(item, ['name']))
          .map((item) => ({ ...item, start_value: Number(item.start_value) })),
    start_facts: isGone('facts') ? [] : draft.facts.filter((fact) => fact.trim()),
    tokens:
      isGone('tokens') || isBlank(draft.tokens)
        ? []
        : placeTokens(draft).map(({ label, actor, zone, x, y, confirmed }) => ({
            label,
            actor: nameOf(actor),
            zone,
            x,
            y,
            confirmed,
          })),
    ai_background: isGone('aiBackground') ? '' : draft.aiBackground,
    ai_criteria: isGone('aiCriteria') ? '' : draft.aiCriteria,
  }
  return { ...toAiDraft(draft, redo, previous.join('\n')), ...details, parts }
}

// --- Svaret läggs in. Alla ger { changes, filled }, där filled är namnen på det som ändrades ---

export function takeScenario(now, before, answer, redo) {
  const changes = {}
  const filled = []
  for (const [field, answerKey, name] of [
    ['title', 'title', 'titel'],
    ['background', 'background', 'bakgrund'],
    ['question', 'question', 'analysfråga'],
    ['timeScale', 'time_scale', 'tidsram'],
  ]) {
    changes[field] = take(now[field], before[field], answer[answerKey] ?? '', redo)
    if (changes[field] !== now[field]) filled.push(name)
  }
  return { changes, filled }
}

export function takeActors(now, before, answer, redo) {
  const actorCount = now.actorCount ?? answer.actors.length
  const changed = new Set()
  const actors = now.actors.map((actor, index) => {
    const made = index < actorCount ? answer.actors[index] : null
    if (!made) return actor
    const merged = { ...actor }
    for (const field of [...ACTOR_TEXTS, 'capabilities']) {
      merged[field] = take(actor[field], before.actors[index][field], made[field], redo)
      if (merged[field] !== actor[field]) changed.add(field)
    }
    return merged
  })
  const filled = [
    changed.has('name') && 'namn',
    (changed.has('goal') || changed.has('secret_goal')) && 'mål',
    changed.has('capabilities') && 'förmågekort',
  ].filter(Boolean)
  return { changes: { actorCount, actors }, filled }
}

// Ger null om spelledaren bytte karta medan AI:n svarade. En borttagen zon kommer inte tillbaka.
export function takeMap(now, before, answer, redo, maps) {
  if (now.map !== before.map || now.mapChosen !== before.mapChosen) return null
  const isNewMap = !before.mapChosen || (redo !== null && before.mapByAi)
  // Skrev spelledaren i zonerna under tiden får kartan vara kvar.
  if (isNewMap && now.zones !== before.zones) return null
  const map = isNewMap
    ? maps.find((template) => template.id === answer.map_template)
    : now.map
  if (map?.id !== answer.map_template) return null
  const zones = (isNewMap ? zonesOf(map) : now.zones).map((zone) => {
    const made = answer.zones.find(({ slot }) => slot === zone.slot)
    if (!made || !zone.name.trim()) return zone
    if (isNewMap) return { ...zone, name: made.name, supports: made.supports }
    const old = before.zones.find(({ slot }) => slot === zone.slot)
    const mayRename = zone.name === old.name && (redo || !isOwnZone(zone))
    return {
      ...zone,
      name: mayRename ? made.name : zone.name,
      supports: take(zone.supports, old.supports, made.supports, redo),
    }
  })
  return {
    changes: { map, zones, mapChosen: true, mapByAi: isNewMap || now.mapByAi },
    filled: ['karta och zoner'],
  }
}

export function takeDetails(now, before, answer, redo) {
  const content = answer.package
  const actors = chosenActors(before).map((actor) => actor.name.trim())
  const zones = usedZones(before)
  const indexOf = (name) => (name === null ? null : actors.indexOf(name))
  const made = {
    cards: content.event_cards.map((card) => ({ ...card, actor: indexOf(card.actor) })),
    indicators: content.indicators.map(
      ({ name, description, start_value, higher_is_better }) => ({
        name,
        description,
        start_value,
        higher_is_better,
      }),
    ),
    facts: content.start_facts,
    tokens: content.tokens.map(({ label, actor, zone, confirmed }) => ({
      label,
      actor: indexOf(actor),
      slot: zones.find(({ name }) => name === zone)?.slot ?? null,
      confirmed,
    })),
    aiBackground: content.ai_background,
    aiCriteria: content.ai_criteria,
  }
  const changes = {}
  const filled = []
  for (const { id, name, fields } of DETAIL_PARTS) {
    if (!answer.created.includes(id)) continue
    for (const field of fields) changes[field] = take(now[field], before[field], made[field], redo)
    if (fields.some((field) => changes[field] !== now[field])) filled.push(name[0].toLowerCase() + name.slice(1))
  }
  return { changes, filled }
}

// --- Det som visas före klicket i steg 4 ---

export function planDetails(draft) {
  const actors = chosenActors(draft)
  const zones = draft.map && !draft.map.fixed ? usedZones(draft) : []
  const blank = blankParts(draft)
  const parts = partsOf(draft)
  const lacking = (field) => actors.some((actor) => isBlank(actor[field]))
  return {
    kept: [
      `Aktörer: ${actors.map((actor) => actor.name.trim()).join(', ')}`,
      draft.map ? `Karta: ${draft.map.name}` : 'Ingen karta, så inga markörer skapas',
      zones.length > 0 && `Zoner: ${zones.map((zone) => zone.name).join(', ')}`,
      ...parts.filter(({ id }) => !blank.includes(id)).map(({ name }) => name),
    ].filter(Boolean),
    created: parts.filter(({ id }) => blank.includes(id)).map(({ name }) => name),
    missing: [
      isBlank(draft.background) && 'bakgrund (steg 1)',
      isBlank(draft.question) && 'analysfråga (steg 1)',
      zones.some((zone) => !zone.supports) && 'vad zonerna stöder (steg 2)',
      lacking('goal') && 'mål (steg 3)',
      lacking('secret_goal') && 'dolda mål (steg 3)',
      lacking('capabilities') && 'förmågekort (steg 3)',
    ].filter(Boolean),
  }
}
