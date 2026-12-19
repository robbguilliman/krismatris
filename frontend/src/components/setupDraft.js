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
  title: '',
  background: '',
  question: '',
  map: null, // kartmallen från backend, null = ingen karta i appen
  zones: [], // { slot, place, name, supports }, se ZoneFields
  actorCount: null,
  actors: ACTOR_COLORS.map(newActor),
  mode: 'full', // läget som spelet startar i, se features.js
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
