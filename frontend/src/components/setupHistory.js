// Ångra i Nytt scenario. Varje ändring sparar utkastet som det var, i en lista med det senaste sist.
// Ett utkast ändras aldrig på plats, så listan tar nästan inget minne.

const MAX_STEPS = 30
const NOT_UNDONE = ['theme', 'aiModel'] // hör till AI-rutan, inte till scenariot

// Vad knappen säger, och steget som ändringen hör till.
const FIELDS = {
  title: ['titeln', 1],
  background: ['bakgrunden', 1],
  question: ['analysfrågan', 1],
  timeScale: ['tidsramen', 1],
  map: ['kartan', 2],
  customMap: ['kartan', 2],
  mapImageId: ['kartbilden', 2],
  mapOverlay: ['rutnätet', 2],
  zones: ['zonerna', 2],
  actorCount: ['antalet aktörer', 3],
  actors: ['aktörerna', 3],
  cards: ['händelsekorten', 4],
  indicators: ['indikatorerna', 4],
  facts: ['startfakta', 4],
  tokens: ['markörerna', 4],
  aiBackground: ['underlaget', 4],
  aiCriteria: ['kriterierna', 4],
  mode: ['läget', 5],
}

// Vägen till texten som ändrades, till exempel "actors.0.goal", eller null om det var något annat.
function typedIn(before, after, path = '') {
  if (typeof before === 'string' && typeof after === 'string') return path
  if (!before || !after || typeof before !== 'object' || typeof after !== 'object') return null
  const keys = Object.keys(after)
  if (keys.length !== Object.keys(before).length) return null
  const changed = keys.filter((key) => before[key] !== after[key])
  return changed.length === 1
    ? typedIn(before[changed[0]], after[changed[0]], `${path}.${changed[0]}`)
    : null
}

// Listan efter en ändring. Allt man skriver i samma fält blir ett enda steg. byAi = AI:n fyllde i.
export function remember(history, before, after, byAi = false) {
  const changed = Object.keys(FIELDS).filter((field) => before[field] !== after[field])
  if (changed.length === 0) return history
  const typed = byAi ? null : typedIn(before, after)
  if (typed !== null && typed === history.at(-1)?.typed) return history
  const [name, step] = FIELDS[changed[0]]
  const label = byAi ? 'det AI:n skrev' : `ändringen i ${name}`
  return [...history, { draft: before, typed, label, step }].slice(-MAX_STEPS)
}

// Utkastet som det var före den senaste ändringen.
export function undoLast(history, draft) {
  const before = { ...history.at(-1).draft }
  for (const field of NOT_UNDONE) before[field] = draft[field]
  return before
}
