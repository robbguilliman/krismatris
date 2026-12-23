// Utkastet till ett nytt scenario. Det finns bara i webbläsaren tills spelet startas.

export const MIN_ACTORS = 2
export const MAX_ACTORS = 6 // upp till sex aktörer
export const MAX_CAPABILITIES = 4 // samma gräns som i backend
const MIN_ZONES = 3 // samma gräns som i backend

// Blå, gul, grön, röd, lila och orange (matchar package_text.py).
export const ACTOR_COLORS = ['#3b82f6', '#eab308', '#22c55e', '#ef4444', '#a855f7', '#f97316']

export const MAX_CARDS = 15
export const MAX_INDICATORS = 3
export const MAX_FACTS = 6
export const MAX_OWN_TOKENS = 14 // med en automatisk per aktör (högst 6) blir det högst 20, som i backend

export const SETUP_STEPS = ['Scenario', 'Karta', 'Aktörer', 'Detaljer', 'Granska och starta']

// start är platsen på kartan där aktören börjar, eller null för den föreslagna.
export const newActor = (color) => ({
  name: '',
  goal: '',
  secret_goal: '',
  color,
  capabilities: [],
  start: null,
})

// Raderna i steg 4. actor är aktörens plats i listan, så att ett namnbyte följer med. På ett kort är
// null alla aktörer, och på en markör är null neutral. slot är platsen på kartan, null = utanför.
export const newCard = () => ({ title: '', text: '', modifier: 0, actor: null })
export const newIndicator = () => ({
  name: '',
  description: '',
  start_value: 5,
  higher_is_better: true,
})
export const newToken = () => ({ label: '', actor: null, slot: null, confirmed: true })

// actorCount är null tills antalet är valt. Alla sex aktörerna finns hela tiden, så att inget
// försvinner om man minskar antalet och sedan ångrar sig.
export const newDraft = () => ({
  id: crypto.getRandomValues(new Uint32Array(1))[0], // så att ett sent AI-svar inte hamnar i ett annat utkast
  theme: '', // ämnet för AI:n, sparas inte
  aiModel: 'sonnet',
  title: '',
  background: '',
  question: '',
  timeScale: '', // valfri grundtidsram för scenariot
  map: null, // kartmallen från backend, null = ingen karta i appen
  customMap: false, // true när spelledaren valt Egen kartbild
  mapImageId: null, // id från POST /api/map-images
  mapOverlay: 'blank', // 'blank' (rutnät), 'hex' (hexagonnät) eller 'none' (fri karta)
  mapChosen: false, // false = inget aktivt val, så AI:n får föreslå
  mapByAi: false, // AI:n valde kartan, så då får den välja en annan när den gör om
  zones: [], // { slot, place, name, supports }, se ZoneFields
  actorCount: null,
  actors: ACTOR_COLORS.map(newActor),
  mode: 'full', // läget som spelet startar i, se features.js
  cards: [], // se newCard
  indicators: [], // se newIndicator
  facts: [], // texter
  tokens: [], // se newToken. En aktör utan egen markör får en, se placeTokens
  zoneOrder: [], // zonernas ordning i mallen som redigeras, så att den sparas likadant. Tom = kartans ordning
  editing: null, // { key, title } för den egna mall som redigeras, null = ett nytt scenario
  aiBackground: '',
  aiCriteria: '',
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
export function usedZones({ map, zones, customMap, mapOverlay }) {
  if (customMap && mapOverlay === 'none') return []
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

// Vilken karta markörernas sparade platser gäller. Byts kartan räknas platserna ut på nytt.
export const mapKeyOf = (draft) =>
  draft.customMap && draft.mapImageId
    ? `egen:${draft.mapImageId}:${draft.mapOverlay}`
    : (draft.map?.id ?? null)

// En markör från en mall har kvar sin plats (at) så länge kartan och zonen är desamma.
const keptPlace = (token, key, slot) =>
  token.at && token.at.map === key && token.at.slot === slot ? token.at : null

// Aktörerna som inte har en egen markör i steg 4. De får en med sitt namn.
export const actorsWithoutToken = (draft) =>
  chosenActors(draft).filter((_, index) => !draft.tokens.some((token) => token.actor === index))

// Platsen där markören står. Finns platsen inte på kartan, till exempel efter ett kartbyte,
// börjar den där aktören börjar. null = utanför zonerna.
export function tokenSlot(token, draft) {
  const zones = usedZones(draft)
  if (zones.some((zone) => zone.slot === token.slot)) return token.slot
  if (token.slot === null || token.actor === null) return null
  return startZone(draft.actors[token.actor], token.actor, zones).slot
}

// Markörerna som spelet startar med, med plats i procent. Står flera i samma zon ställs de under
// varandra. Tomt utan karta.
export function placeTokens(draft) {
  const zones = usedZones(draft)
  const actors = chosenActors(draft)
  const key = mapKeyOf(draft)
  const isOwn = (token) => token.label.trim() && (token.actor ?? 0) < actors.length
  if (draft.customMap && draft.mapImageId && draft.mapOverlay === 'none') {
    // Utan rutnät finns inga zoner. Markörer från en mall står kvar där de stod.
    const own = draft.tokens.filter(isOwn).map((token, index) => {
      const kept = keptPlace(token, key, null)
      return {
        label: token.label,
        actor: token.actor,
        zone: null,
        x: kept ? kept.x : round(18 + (index % 7) * 12),
        y: kept ? kept.y : index % 2 === 0 ? 32 : 64,
        confirmed: token.confirmed,
      }
    })
    const automatic = actorsWithoutToken(draft).map((actor) => {
      const index = actors.indexOf(actor)
      return {
        label: actor.name.trim().slice(0, 40),
        actor: index,
        zone: null,
        x: round(18 + index * 12),
        y: index % 2 === 0 ? 32 : 64,
        confirmed: true,
      }
    })
    return [...own, ...automatic]
  }
  if (zones.length === 0) return []
  const own = draft.tokens
    .filter(isOwn)
    .map((token) => ({ ...token, slot: tokenSlot(token, draft) }))
  const automatic = actorsWithoutToken(draft).map((actor) => {
    const index = actors.indexOf(actor)
    return {
      label: actor.name.trim().slice(0, 40), // samma gräns som i backend
      actor: index,
      slot: startZone(actor, index, zones).slot,
      confirmed: true,
    }
  })
  const tokens = [...own, ...automatic]
  return tokens.map((token, index) => {
    const isBeside = (other) => other.slot === token.slot
    const before = tokens.slice(0, index).filter(isBeside).length
    const zone = zones.find(({ slot }) => slot === token.slot)
    const kept = keptPlace(token, key, token.slot)
    if (kept) return { ...token, zone: zone?.name ?? null, x: kept.x, y: kept.y }
    // Utanför zonerna står de i kartans vänstra kant, som i package_text.py.
    if (!zone) return { ...token, zone: null, x: 5, y: 93 - 8 * (before % 11) }
    const together = tokens.filter(isBeside).length
    const height = zone.bottom - zone.top
    const top = height > 20 ? height * 0.2 : 0 // stora zoner har sitt namn överst
    return {
      ...token,
      zone: zone.name,
      x: round((zone.left + zone.right) / 2),
      y: round(zone.top + top + ((height - top) * (before + 0.5)) / together),
    }
  })
}

const repeated = (names) => names.find((name, index) => names.indexOf(name) !== index)

// Det första som är fel i steg 4, som { part, text }, eller null. part är som DetailPart i backend.
export function detailProblem(draft) {
  const count = chosenActors(draft).length
  const find = (part, rows, check) => {
    const index = rows.findIndex((row) => check(row))
    return index < 0 ? null : { part, text: check(rows[index], index + 1) }
  }
  const twice = (part, names, what) => {
    const name = repeated(names)
    return name ? { part, text: `${what} ${name} finns två gånger` } : null
  }
  const gone = (row) => row.actor !== null && row.actor >= count
  return (
    find('event_cards', draft.cards, (card, number) => {
      if (!card.title.trim()) return `Händelsekort ${number} behöver en titel`
      if (!card.text.trim()) return `Kortet ${card.title.trim()} behöver en text`
      return gone(card) && `Kortet ${card.title.trim()} gäller en aktör som inte är med`
    }) ??
    find('indicators', draft.indicators, (item, number) => {
      if (!item.name.trim()) return `Indikator ${number} behöver ett namn`
      const start = Number(item.start_value)
      const isValid = item.start_value !== '' && Number.isInteger(start) && start >= 0 && start <= 10
      return !isValid && `Startvärdet för ${item.name.trim()} ska vara 0 till 10`
    }) ??
    twice('indicators', draft.indicators.map((item) => item.name.trim()), 'Indikatorn') ??
    find('start_facts', draft.facts, (fact, number) => !fact.trim() && `Startfaktum ${number} är tomt`) ??
    (draft.map &&
      find('tokens', draft.tokens, (token, number) => {
        if (!token.label.trim()) return `Markör ${number} behöver ett namn`
        return gone(token) && `Markören ${token.label.trim()} hör till en aktör som inte är med`
      })) ??
    null
  )
}

// Vad som saknas i steget (1 till 4), eller null när det är klart.
export function problemIn(step, draft) {
  if (step === 4) return detailProblem(draft)?.text ?? null
  if (step === 1) return draft.title.trim() ? null : 'Skriv en titel'
  if (step === 2) {
    if (draft.customMap) {
      return draft.mapImageId ? null : 'Ladda upp en egen kartbild, eller välj en färdig karta'
    }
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
  if (cardless) return `Ett förmågekort hos ${cardless.name.trim()} behöver ett namn`
  // kontrollera antal gånger för bonuskort så att steg 4 och 5 inte öppnas med ogiltigt antal
  for (const actor of actors) {
    const bad = actor.capabilities.find((card) => {
      if (card.kind !== 'bonus') return false
      const uses = Number(card.uses)
      return card.uses === '' || card.uses === null || !Number.isInteger(uses) || uses < 1 || uses > 20
    })
    if (bad) {
      return `Antal gånger för ${bad.name.trim()} hos ${actor.name.trim()} ska vara 1 till 20`
    }
  }
  return null
}

// Det första steget som inte är klart, eller det sista om allt är klart.
export const firstOpenStep = (draft) =>
  [1, 2, 3, 4].find((step) => problemIn(step, draft)) ?? SETUP_STEPS.length

// Antalet gånger gäller bara bonuskort. Privilegierade kort är obegränsade.
export const toCapability = (card) => ({
  ...card,
  uses: card.kind === 'bonus' ? Number(card.uses) : null,
})

// Zonerna i mallens ordning, och nya zoner sist i kartans ordning.
function inOrder(zones, order) {
  const rank = (zone) => {
    const index = order.indexOf(zone.slot)
    return index < 0 ? order.length : index
  }
  return [...zones].sort((a, b) => rank(a) - rank(b)) // sort är stabil, så kartans ordning står kvar
}

// Hela scenariot i samma format som ScenarioPackage i backend. Det används både när spelet startar
// och när det sparas som mall, så att båda alltid får med allt.
export function toPackage(draft) {
  const nameOf = (index) => (index === null ? null : draft.actors[index].name.trim())
  const hasCustom = Boolean(draft.customMap && draft.mapImageId)
  const customTemplate = draft.mapOverlay === 'hex' ? 'hex' : 'blank'
  return {
    title: draft.title,
    background: draft.background,
    question: draft.question,
    time_scale: draft.timeScale,
    default_mode: draft.mode,
    ...(hasCustom
      ? { map_template: customTemplate, map_image_id: draft.mapImageId, map_overlay: draft.mapOverlay }
      : draft.map && { map_template: draft.map.id }), // utan karta finns inga markörer
    zones:
      hasCustom || draft.map?.fixed
        ? []
        : inOrder(usedZones(draft), draft.zoneOrder ?? []).map(({ slot, name, supports }) => ({
            slot,
            name,
            supports,
          })),
    actors: chosenActors(draft).map(({ name, goal, secret_goal, color, capabilities }) => ({
      name,
      goal,
      secret_goal,
      color,
      capabilities: capabilities.map(toCapability),
    })),
    event_cards: draft.cards.map((card) => ({ ...card, actor: nameOf(card.actor) })),
    indicators: draft.indicators.map((item) => ({
      ...item,
      start_value: Number(item.start_value),
    })),
    start_facts: draft.facts,
    tokens: placeTokens(draft).map(({ label, actor, zone, x, y, confirmed }) => ({
      label,
      actor: nameOf(actor),
      zone,
      x,
      y,
      confirmed,
    })),
    ai_background: draft.aiBackground,
    ai_criteria: draft.aiCriteria,
  }
}

// Det som skickas till backend när spelet startas.
export function toScenario(draft) {
  const { default_mode: mode, map_template = null, tokens, ...content } = toPackage(draft)
  const hasMap = Boolean(draft.map || (draft.customMap && draft.mapImageId))
  return { ...content, mode, map_template, tokens: hasMap ? tokens : null }
}

// Steget där ett fel från servern hör hemma. Felet börjar med delens namn, se PART_NAMES i backend.
export function stepOfError(message) {
  if (/^(Händelsekort|Indikator|Startfakt|Markör|AI-)/.test(message)) return 4
  if (/^Aktör/.test(message)) return 3
  if (/^(Zon|Kart|Välj)/.test(message)) return 2
  return /^(Titel|Bakgrund|Analysfråga|Tidsram)|inbyggd/.test(message) ? 1 : null
}

// Gör om ett befintligt scenariopaket (t.ex. en inbyggd eller egen mall) till ett redigerbart
// utkast för 5-stegsguiden Nytt scenario. Med keepTitle (Redigera) behålls titeln, annars får
// kopian ett tillägg. Sparas utkastet utan ändringar blir paketet likadant, se test_draft_roundtrip.py.
export function fromPackage(pkg, maps, { copyTitle = false, keepTitle = false } = {}) {
  const base = newDraft()
  const rawTitle = (pkg.title ?? '').trim()
  const suffix = copyTitle ? ' (egen)' : ' (kopia)'
  const title =
    keepTitle || rawTitle.endsWith(suffix)
      ? rawTitle
      : `${rawTitle.slice(0, 120 - suffix.length).trimEnd()}${suffix}`

  const customMap = Boolean(pkg.map_image_id)
  const mapOverlay = customMap ? (pkg.map_overlay ?? 'blank') : 'blank'
  const mapId = customMap
    ? mapOverlay === 'none'
      ? null
      : mapOverlay
    : (pkg.map_template ?? null)
  const found = mapId ? (maps.find((option) => option.id === mapId) ?? null) : null
  // En karta med namngivna zoner men inga zoner i mallen betyder ingen karta.
  const map = found && !customMap && !found.fixed && !(pkg.zones ?? []).length ? null : found
  const mapKey = customMap ? `egen:${pkg.map_image_id}:${mapOverlay}` : (map?.id ?? null)

  const bySlot = new Map((pkg.zones ?? []).map((zone) => [zone.slot, zone]))
  const zones =
    !customMap && map && !map.fixed
      ? map.slots.map(({ slot, label }) => {
          const saved = bySlot.get(slot)
          return {
            slot,
            place: label,
            name: saved?.name ?? '',
            supports: saved?.supports ?? '',
          }
        })
      : []

  const sourceActors = (pkg.actors ?? []).slice(0, MAX_ACTORS)
  const actorIndex = new Map(sourceActors.map((actor, index) => [actor.name, index]))
  const zoneSlotByName = new Map(
    map?.fixed
      ? map.slots.map((slot) => [slot.label, slot.slot])
      : zones.filter((zone) => zone.name.trim()).map((zone) => [zone.name.trim(), zone.slot]),
  )

  const tokens = (pkg.tokens ?? []).slice(0, MAX_OWN_TOKENS).map((token) => ({
    label: token.label ?? '',
    actor:
      token.actor !== null && token.actor !== undefined && actorIndex.has(token.actor)
        ? actorIndex.get(token.actor)
        : null,
    slot: token.zone ? (zoneSlotByName.get(token.zone) ?? null) : null,
    confirmed: token.confirmed ?? true,
  }))
  // Platsen i mallen följer med, så att markören står kvar där den stod (se placeTokens).
  tokens.forEach((token, index) => {
    const { x, y } = pkg.tokens[index]
    if (typeof x === 'number' && typeof y === 'number') {
      token.at = { map: mapKey, slot: token.slot, x, y }
    }
  })

  const actors = ACTOR_COLORS.map((fallbackColor, index) => {
    const src = sourceActors[index]
    if (!src) return newActor(fallbackColor)
    const firstToken = tokens.find((token) => token.actor === index && token.slot)
    return {
      name: src.name ?? '',
      goal: src.goal ?? '',
      secret_goal: src.secret_goal ?? '',
      color: src.color || fallbackColor,
      capabilities: (src.capabilities ?? []).slice(0, MAX_CAPABILITIES).map((card) => ({
        name: card.name ?? '',
        text: card.text ?? '',
        kind: card.kind === 'privileged' ? 'privileged' : 'bonus',
        value: card.value ?? 1,
        uses: card.kind === 'bonus' ? (card.uses ?? 1) : null,
      })),
      start: firstToken?.slot ?? null,
    }
  })

  return {
    ...base,
    title,
    background: pkg.background ?? '',
    question: pkg.question ?? '',
    timeScale: pkg.time_scale ?? '',
    mode: pkg.default_mode === 'grund' ? 'grund' : 'full',
    map,
    customMap,
    mapImageId: customMap ? pkg.map_image_id : null,
    mapOverlay,
    mapChosen: true,
    mapByAi: false,
    zones,
    zoneOrder: (pkg.zones ?? []).map((zone) => zone.slot),
    actorCount: sourceActors.length >= MIN_ACTORS ? sourceActors.length : null,
    actors,
    cards: (pkg.event_cards ?? []).slice(0, MAX_CARDS).map((card) => ({
      title: card.title ?? '',
      text: card.text ?? '',
      modifier: card.modifier ?? 0,
      actor:
        card.actor !== null && card.actor !== undefined && actorIndex.has(card.actor)
          ? actorIndex.get(card.actor)
          : null,
    })),
    indicators: (pkg.indicators ?? []).slice(0, MAX_INDICATORS).map((item) => ({
      name: item.name ?? '',
      description: item.description ?? '',
      start_value: item.start_value ?? 5,
      higher_is_better: item.higher_is_better ?? true,
    })),
    facts: [...(pkg.start_facts ?? []).slice(0, MAX_FACTS)],
    tokens,
    aiBackground: pkg.ai_background ?? '',
    aiCriteria: pkg.ai_criteria ?? '',
  }
}

const DRAFT_STORAGE_KEY = 'krismatris-nytt-utkast'

// Delat utkastlager i minne + sessionStorage så både Nytt scenario och "Anpassa som eget scenario"
// på mallkorten läser och skriver samma utkast utan att dra in hela NewScenario-paketet på startsidan.
let keptDraft = null
let keptHistory = [] // se setupHistory.js

export function readDraft() {
  if (keptDraft) return keptDraft
  try {
    const raw = sessionStorage.getItem(DRAFT_STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (parsed && typeof parsed === 'object') {
      keptDraft = { ...newDraft(), ...parsed }
      return keptDraft
    }
  } catch {
    // Privat läge eller ogiltig JSON: börja tomt.
  }
  return null
}

export const readHistory = () => keptHistory

export function hasDraft() {
  const current = readDraft()
  if (!current) return false
  return Boolean(
    current.title?.trim() ||
      current.background?.trim() ||
      current.theme?.trim() ||
      current.actorCount,
  )
}

export function writeDraft(draft, history) {
  keptDraft = draft
  keptHistory = history
  try {
    sessionStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(draft))
  } catch {
    // Ignorera lagringskvot eller privat läge.
  }
}

export function seedDraft(draft) {
  writeDraft(draft, [])
}

export function forgetDraft() {
  keptDraft = null
  keptHistory = []
  try {
    sessionStorage.removeItem(DRAFT_STORAGE_KEY)
  } catch {
    // Ignorera.
  }
}
