// Alla anrop till backend samlas här. Adresserna är relativa: Vite-proxyn
// skickar /api vidare till FastAPI på port 8000.

async function request(path, method = 'GET', body) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  return response.json()
}

// Backend skickar sina felmeddelanden i "detail". Vid valideringsfel är det en lista.
async function readError(response) {
  const data = await response.json().catch(() => null)
  if (typeof data?.detail === 'string') return data.detail
  if (response.status === 422) return 'Något fält är tomt eller felaktigt ifyllt'
  if (response.status === 502) return 'Ingen kontakt med backend. Är den startad?'
  return `Servern svarade med fel ${response.status}`
}

export const getScenarios = () => request('/scenarios')

export const getScenario = (id) => request(`/scenarios/${id}`)

// Det gemensamma läget, utan dolda mål och anteckningar. Servern filtrerar.
export const getProjectorScenario = (id) => request(`/scenarios/${id}?view=projector`)

// Bara ett nummer som ökar när något har ändrats.
export const getRevision = (id) => request(`/scenarios/${id}/revision`)

export const revealGoals = (scenarioId) =>
  request(`/scenarios/${scenarioId}/reveal-goals`, 'POST')

// goalResult är 'uppnått', 'delvis', 'inte' eller null.
export const updateGoalResult = (actorId, goalResult) =>
  request(`/actors/${actorId}`, 'PATCH', { goal_result: goalResult })

export const createScenario = (scenario) => request('/scenarios', 'POST', scenario)

export const createActor = (scenarioId, actor) =>
  request(`/scenarios/${scenarioId}/actors`, 'POST', actor)

export const createCapability = (scenarioId, actorId, capability) =>
  request(`/scenarios/${scenarioId}/actors/${actorId}/capabilities`, 'POST', capability)

export const createAction = (scenarioId, action) =>
  request(`/scenarios/${scenarioId}/actions`, 'POST', action)

export const updateAction = (actionId, changes) => request(`/actions/${actionId}`, 'PUT', changes)

// strong = { strong_pro, strong_counter, capability_ids }. Servern räknar ut modifieraren och
// slår tärningen.
export const adjudicateAction = (actionId, strong) =>
  request(`/actions/${actionId}/adjudicate`, 'POST', strong)

// AI-rådgivarens förslag. Det sparas inte och påverkar inget slag.
export const getAdvice = (actionId) => request(`/actions/${actionId}/advice`, 'POST')

// AI:ns utkast till vad som hände. Det sparas först när spelledaren väljer det.
export const getNarrativeDraft = (actionId) =>
  request(`/actions/${actionId}/narrative-draft`, 'POST')

// Lägger tillbaka ett kort i leken, innan något i draget är avgjort.
export const returnCard = (cardId) => request(`/cards/${cardId}/return`, 'POST')

// insight = { kind, text, action_id }. action_id är null när den gäller hela draget.
export const createInsight = (scenarioId, insight) =>
  request(`/scenarios/${scenarioId}/insights`, 'POST', insight)

export const deleteInsight = (insightId) => request(`/insights/${insightId}`, 'DELETE')

// fact = { text, source_action_id }. source_action_id är null när spelledaren lägger till det.
export const createFact = (scenarioId, fact) =>
  request(`/scenarios/${scenarioId}/facts`, 'POST', fact)

// actionId är handlingen som gjorde att faktumet inte gäller längre, eller null.
export const revokeFact = (factId, actionId) =>
  request(`/facts/${factId}/revoke`, 'POST', { action_id: actionId })

// Bara för fakta som lades till i det aktuella draget.
export const deleteFact = (factId) => request(`/facts/${factId}`, 'DELETE')

// indicator = { name, description, start_value, higher_is_better }
export const createIndicator = (scenarioId, indicator) =>
  request(`/scenarios/${scenarioId}/indicators`, 'POST', indicator)

// change = { delta, reason, action_id }. action_id är null om ingen handling låg bakom.
export const createIndicatorChange = (indicatorId, change) =>
  request(`/indicators/${indicatorId}/changes`, 'POST', change)

// Bara för ändringar i det aktuella draget.
export const deleteIndicatorChange = (changeId) =>
  request(`/indicator-changes/${changeId}`, 'DELETE')

// Börjar om från drag 1. Går inte att ångra.
export const resetScenario = (scenarioId) => request(`/scenarios/${scenarioId}/reset`, 'POST')

export const nextTurn = (scenarioId) => request(`/scenarios/${scenarioId}/next-turn`, 'POST')

export const updateScenario = (scenarioId, changes) =>
  request(`/scenarios/${scenarioId}`, 'PATCH', changes)

export const getReport = (scenarioId) => request(`/scenarios/${scenarioId}/report`)

// position = { x, y } i procent av kartans storlek, och action_id om flytten hör till en handling.
export const updateToken = (tokenId, position) => request(`/tokens/${tokenId}`, 'PATCH', position)

export const drawCard = (scenarioId) => request(`/scenarios/${scenarioId}/draw-card`, 'POST')
