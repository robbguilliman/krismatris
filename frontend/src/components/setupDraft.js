// Utkastet till ett nytt scenario. Det finns bara i webbläsaren tills spelet startas.

export const MIN_ACTORS = 2
export const MAX_ACTORS = 4
export const MAX_CAPABILITIES = 4 // samma gräns som i backend
const MIN_ZONES = 3 // samma gräns som i backend

// Blå, gul, grön och röd, som aktörerna i exempelscenariot.
export const ACTOR_COLORS = ['#3b82f6', '#eab308', '#22c55e', '#ef4444']

export const SETUP_STEPS = ['Scenario', 'Karta', 'Aktörer', 'Granska och starta']

// start är platsen på kartan där aktören börjar, eller null för den föreslagna.
export const newActor = (color) => ({
  name: '',
  goal: '',
  secret_goal: '',
  color,
  capabilities: [],
  start: null,
})

// actorCount är null tills antalet är valt. Alla fyra aktörerna finns hela tiden, så att inget
// försvinner om man minskar antalet och sedan ångrar sig.
export const newDraft = () => ({
  theme: '', // ämnet för AI:n, sparas inte
  aiModel: 'sonnet',
  title: '',
  background: '',
  question: '',
  map: null, // kartmallen från backend, null = ingen karta i appen
  mapChosen: false, // false = inget aktivt val, så AI:n får föreslå
  zones: [], // { slot, place, name, supports }, se ZoneFields
  actorCount: null,
  actors: ACTOR_COLORS.map(newActor),
  mode: 'full', // läget som spelet startar i, se features.js
  details: null, // { preview, cost }, det som AI:n har skapat. Betalt, så det ska inte försvinna
})

export const capitalize = (text) => text[0].toUpperCase() + text.slice(1)

// Zonerna får platsernas namn från början, till exempel Hamnen.
export const zonesOf = (map) =>
  !map || map.fixed
    ? []
    : map.slots.map(({ slot, label }) => ({
        slot,
        place: label,
        name: capitalize(label),
        supports: '',
      }))

// Zonerna som används, med sina ytor på kartan.
export function usedZones({ map, zones }) {
  if (!map) return []
  if (map.fixed) return map.slots.map((place) => ({ ...place, name: place.label, supports: '' }))
  return zones
    .filter((zone) => zone.name.trim())
    .map((zone) => ({
      ...map.slots.find((place) => place.slot === zone.slot),
      name: zone.name.trim(),
      supports: zone.supports.trim(),
    }))
}

export const chosenActors = (draft) => draft.actors.slice(0, draft.actorCount ?? 0)

// Zonen där aktör nummer index (från 0) börjar. Utan eget val sprids aktörerna ut över kartan,
// på samma sätt som pick_start i backend/zones.py.
export function startZone(actor, index, zones) {
  const step = Math.max(1, Math.floor(zones.length / MAX_ACTORS))
  return (
    zones.find((zone) => zone.slot === actor.start) ?? zones[(index * step) % zones.length]
  )
}

const round = (value) => Math.round(value * 10) / 10

// En markör per aktör. Börjar flera i samma zon ställs de under varandra.
export function placeActors(draft) {
  const zones = usedZones(draft)
  if (zones.length === 0) return []
  const actors = chosenActors(draft)
  const starts = actors.map((actor, index) => startZone(actor, index, zones))
  return actors.map((actor, index) => {
    const zone = starts[index]
    const together = starts.filter((start) => start === zone).length
    const before = starts.slice(0, index).filter((start) => start === zone).length
    const height = zone.bottom - zone.top
    const top = height > 20 ? height * 0.2 : 0 // stora zoner har sitt namn överst
    return {
      label: actor.name.trim().slice(0, 40), // samma gräns som i backend
      zone,
      x: round((zone.left + zone.right) / 2),
      y: round(zone.top + top + ((height - top) * (before + 0.5)) / together),
    }
  })
}

const repeated = (names) => names.find((name, index) => names.indexOf(name) !== index)

// Vad som saknas i steget (1 till 3), eller null när det är klart.
export function problemIn(step, draft) {
  if (step === 1) return draft.title.trim() ? null : 'Skriv en titel'
  if (step === 2) {
    if (!draft.map) return null
    const names = usedZones(draft).map((zone) => zone.name)
    if (names.length < MIN_ZONES) return `Minst ${MIN_ZONES} zoner behöver ett namn`
    const twice = repeated(names)
    return twice ? `Två zoner heter ${twice}. Byt namn på den ena` : null
  }
  if (!draft.actorCount) return 'Välj hur många aktörer som deltar'
  const actors = chosenActors(draft)
  const nameless = actors.findIndex((actor) => !actor.name.trim())
  if (nameless >= 0) return `Aktör ${nameless + 1} behöver ett namn`
  const twice = repeated(actors.map((actor) => actor.name.trim()))
  if (twice) return `Två aktörer heter ${twice}. Byt namn på den ena`
  const cardless = actors.find((actor) => actor.capabilities.some((card) => !card.name.trim()))
  return cardless ? `Ett förmågekort hos ${cardless.name.trim()} behöver ett namn` : null
}

// Det första steget som inte är klart, eller det sista om allt är klart.
export const firstOpenStep = (draft) =>
  [1, 2, 3].find((step) => problemIn(step, draft)) ?? SETUP_STEPS.length

// Antalet gånger gäller bara bonuskort. Privilegierade kort är obegränsade.
export const toCapability = (card) => ({
  ...card,
  uses: card.kind === 'bonus' ? Number(card.uses) : null,
})

// En zon är spelledarens egen om namnet är ändrat eller om det står vad den stöder.
const isOwnZone = ({ name, place, supports }) =>
  name.trim() !== capitalize(place) || supports.trim() !== ''

// Det som skickas till AI:n. Det som är tomt får den fylla i.
export const toAiDraft = (draft) => ({
  model: draft.aiModel,
  theme: draft.theme,
  title: draft.title,
  background: draft.background,
  question: draft.question,
  mode: draft.mode,
  map_template: draft.map?.id ?? null,
  map_chosen: draft.mapChosen,
  zones: draft.zones
    .filter((zone) => zone.name.trim())
    .map((zone) => ({
      slot: zone.slot,
      name: zone.name,
      supports: zone.supports,
      own: isOwnZone(zone),
    })),
  actors: chosenActors(draft).map((actor) => ({
    name: actor.name,
    goal: actor.goal,
    secret_goal: actor.secret_goal,
    color: actor.color,
    capabilities: actor.capabilities.map(toCapability),
    start: actor.start,
  })),
})

// Skissen från AI:n, men bara där utkastet fortfarande är tomt. Spelledaren kan ha skrivit mer
// medan AI:n svarade. Ger ändringarna, och namnen på det som fylldes i.
export function fillDraft(draft, sketch, maps) {
  const changes = {}
  const filled = []
  for (const [field, name] of [
    ['title', 'titel'],
    ['background', 'bakgrund'],
    ['question', 'analysfråga'],
  ]) {
    if (!draft[field].trim() && sketch[field]) {
      changes[field] = sketch[field]
      filled.push(name)
    }
  }
  const map = maps.find((template) => template.id === sketch.map_template) ?? null
  if (!draft.mapChosen) {
    Object.assign(changes, { map, zones: zonesOf(map), mapChosen: true })
    filled.push(map ? `karta (${map.name})` : 'ingen karta')
  }
  const count = draft.actorCount ?? sketch.actors.length
  const actors = draft.actors.map((actor, index) => {
    const made = index < count ? sketch.actors[index] : null
    if (!made) return actor
    const merged = { ...actor }
    for (const field of ['name', 'goal', 'secret_goal']) {
      if (!actor[field].trim()) merged[field] = made[field]
    }
    return merged
  })
  const changed = (field) => actors.some((actor, i) => actor[field] !== draft.actors[i][field])
  if (changed('name')) filled.push('aktörer')
  if (changed('goal') || changed('secret_goal')) filled.push('mål')
  return { changes: { ...changes, actorCount: count, actors }, filled }
}

// Det som skickas till backend när spelet startas.
export function toScenario(draft) {
  const places = placeActors(draft)
  return {
    title: draft.title,
    background: draft.background,
    question: draft.question,
    mode: draft.mode,
    map_template: draft.map?.id ?? null,
    zones: draft.map?.fixed
      ? []
      : usedZones(draft).map(({ slot, name, supports }) => ({ slot, name, supports })),
    actors: chosenActors(draft).map((actor, index) => ({
      name: actor.name,
      goal: actor.goal,
      secret_goal: actor.secret_goal,
      color: actor.color,
      capabilities: actor.capabilities.map(toCapability),
      x: places[index]?.x ?? null,
      y: places[index]?.y ?? null,
    })),
  }
}
