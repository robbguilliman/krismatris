import { readCode } from './accessCode.js'

// Alla anrop till backend samlas här. Adresserna är relativa: Vite-proxyn
// skickar /api vidare till FastAPI på port 8000.

// App.jsx anger funktionen som visar dialogen. Den ger ett löfte om en ny kod, eller null.
let askForCode = null
let openQuestion = null // flera anrop som nekas samtidigt delar på en dialog

export function setCodeQuestion(ask) {
  askForCode = ask
}

// Samma sak för frågan om motivering. Den får serverns förklaring och ger en text, eller null.
let askForReason = null

export function setReasonQuestion(ask) {
  askForReason = ask
}

async function askOnce() {
  openQuestion ??= askForCode().finally(() => {
    openQuestion = null
  })
  return openQuestion
}

// Skickar anropet med koden i X-Access-Code. Tom kod betyder publik.
// read tolkar svaret, till exempel som en fil.
async function send(path, method, body, code, read = (response) => response.json()) {
  const headers = {}
  if (body && !(body instanceof Blob)) headers['Content-Type'] = 'application/json'
  if (code) headers['X-Access-Code'] = code
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    // En fil skickas som den är, allt annat som JSON.
    body: body && !(body instanceof Blob) ? JSON.stringify(body) : body,
  })
  if (!response.ok) {
    const error = new Error(await readError(response))
    error.status = response.status
    error.canForce = response.headers.has('X-Can-Force')
    throw error
  }
  return read(response)
}

// Nekas anropet frågar vi efter spelledarkoden och försöker igen. Sidan laddas inte om,
// så text som redan är skriven finns kvar.
async function requestWithCode(path, method, body, read) {
  const code = readCode()
  try {
    return await send(path, method, body, code, read)
  } catch (error) {
    if (![401, 403].includes(error.status) || !askForCode) throw error
    // Koden kan ha bytts av ett annat anrop medan vi väntade på svaret.
    if (readCode() === code && !(await askOnce())) throw error
    return send(path, method, body, readCode(), read)
  }
}

// canForce betyder att en regel säger nej, men att spelledaren får gå förbi den. Då frågar vi efter
// en motivering och skickar anropet igen. Andra fel går inte att gå förbi, till exempel en funktion
// som är avslagen i grundläget.
async function request(path, method = 'GET', body) {
  try {
    return await requestWithCode(path, method, body)
  } catch (error) {
    if (!error.canForce || !askForReason) throw error
    const reason = await askForReason(error.message)
    if (!reason) throw error
    return requestWithCode(path, method, { ...body, force: true, reason })
  }
}

// Läsningen svarar alla roller, men med olika mycket. Spelledarens sidor behöver allt, så
// de kontrollerar rollen först. Den godkända koden sparas, så frågan ställs bara en gång per kod.
let approvedCode = null

async function requestAsGm(path) {
  const code = readCode()
  if (!code || code !== approvedCode) {
    const { role } = await request('/me')
    if (role !== 'gm' && readCode() === code && !(await askOnce())) {
      throw new Error('Det här kräver spelledarkoden')
    }
    approvedCode = readCode()
  }
  return request(path)
}

// Backend skickar sina felmeddelanden i "detail". Vid valideringsfel är det en lista.
async function readError(response) {
  const data = await response.json().catch(() => null)
  if (typeof data?.detail === 'string') return data.detail
  if (response.status === 422) return 'Något fält är tomt eller felaktigt ifyllt'
  if (response.status === 502) return 'Ingen kontakt med backend. Är den startad?'
  return `Servern svarade med fel ${response.status}`
}

// Vem koden hör till. Fel kod ger ett fel med status 401, utan dialog.
export const getMe = (code) => send('/me', 'GET', undefined, code)

// Spelarlänkarna, sekreterarlänken och datorns adresser. Bara för spelledaren.
export const getInvites = (scenarioId) => request(`/scenarios/${scenarioId}/invites`)
export const getScribeInvite = (scenarioId) => request(`/scenarios/${scenarioId}/scribe-invite`)
// En QR-kod som { size, path }. Den ritas på datorn, ingen extern tjänst får länken.
export const createQr = (text) => request('/qr', 'POST', { text })
export const getNetwork = () => request('/network')

export const getScenarios = () => request('/scenarios')

export const getScenario = (id) => requestAsGm(`/scenarios/${id}`)

// Det gemensamma läget. Projektorn är publik och skickar aldrig någon kod, så servern
// utelämnar dolda mål och anteckningar.
export const getProjectorScenario = (id) => send(`/scenarios/${id}`, 'GET')

// Spelledarvyns egen kontroll var tredje sekund. Misslyckas den visas ingen dialog.
export const refreshScenario = (id) => send(`/scenarios/${id}`, 'GET', undefined, readCode())

// Spelarvyn. Spelarkoden skickas med, och ett nekat anrop frågar aldrig efter spelledarkoden.
const sendAsPlayer = (path, method, body) => send(path, method, body, readCode())

export const getPlayerScenario = (id) => sendAsPlayer(`/scenarios/${id}`, 'GET')

export const createOwnAction = (scenarioId, action) =>
  sendAsPlayer(`/scenarios/${scenarioId}/actions`, 'POST', action)

export const updateOwnAction = (id, changes) => sendAsPlayer(`/actions/${id}`, 'PUT', changes)

export const createCounter = (actionId, text) =>
  sendAsPlayer(`/actions/${actionId}/counters`, 'POST', { text })

export const deleteOwnCounter = (id) => sendAsPlayer(`/counters/${id}`, 'DELETE')

// Sekreterarvyn (servant). Skickar sekreterarens kod och öppnar aldrig spelledardialogen
// eller "Gör ändå".
export const getScribeScenario = (id) => sendAsPlayer(`/scenarios/${id}`, 'GET')
export const getScribeReport = (id) => sendAsPlayer(`/scenarios/${id}/report`, 'GET')
export const saveScribeConclusions = (id, conclusions) =>
  sendAsPlayer(`/scenarios/${id}`, 'PATCH', { conclusions })
export const moveScribeToken = (tokenId, position) =>
  sendAsPlayer(`/tokens/${tokenId}`, 'PATCH', position)
export const confirmScribeToken = (tokenId) => sendAsPlayer(`/tokens/${tokenId}/confirm`, 'POST')
export const hideScribeToken = (tokenId) => sendAsPlayer(`/tokens/${tokenId}/hide`, 'POST')
export const createScribeAnnotation = (scenarioId, annotation) =>
  sendAsPlayer(`/scenarios/${scenarioId}/annotations`, 'POST', annotation)
export const deleteScribeAnnotation = (annotationId) =>
  sendAsPlayer(`/annotations/${annotationId}`, 'DELETE')
export const clearScribeAnnotations = (scenarioId) =>
  sendAsPlayer(`/scenarios/${scenarioId}/annotations`, 'DELETE')
export const createScribeFact = (scenarioId, fact) =>
  sendAsPlayer(`/scenarios/${scenarioId}/facts`, 'POST', fact)
export const revokeScribeFact = (factId, actionId = null) =>
  sendAsPlayer(`/facts/${factId}/revoke`, 'POST', { action_id: actionId })
export const restoreScribeFact = (factId) => sendAsPlayer(`/facts/${factId}/restore`, 'POST')
export const deleteScribeFact = (factId) => sendAsPlayer(`/facts/${factId}`, 'DELETE')
export const changeScribeIndicator = (indicatorId, change) =>
  sendAsPlayer(`/indicators/${indicatorId}/changes`, 'POST', change)
export const deleteScribeIndicatorChange = (changeId) =>
  sendAsPlayer(`/indicator-changes/${changeId}`, 'DELETE')
export const createScribeInsight = (scenarioId, insight) =>
  sendAsPlayer(`/scenarios/${scenarioId}/insights`, 'POST', insight)
export const updateScribeInsight = (insightId, changes) =>
  sendAsPlayer(`/insights/${insightId}`, 'PATCH', changes)
export const deleteScribeInsight = (insightId) => sendAsPlayer(`/insights/${insightId}`, 'DELETE')
export const createScribeNote = (scenarioId, text) =>
  sendAsPlayer(`/scenarios/${scenarioId}/notes`, 'POST', { text })
export const updateScribeNote = (noteId, text) =>
  sendAsPlayer(`/notes/${noteId}`, 'PATCH', { text })
export const deleteScribeNote = (noteId) => sendAsPlayer(`/notes/${noteId}`, 'DELETE')
export const createScribeActionItem = (scenarioId, item) =>
  sendAsPlayer(`/scenarios/${scenarioId}/action-items`, 'POST', item)
export const updateScribeActionItem = (itemId, fields) =>
  sendAsPlayer(`/action-items/${itemId}`, 'PATCH', fields)
export const deleteScribeActionItem = (itemId) =>
  sendAsPlayer(`/action-items/${itemId}`, 'DELETE')

// Vem som har svarat efter spelet, och spelarens eget svar. Spelledarvyn frågar ofta, så anropet öppnar
// aldrig dialogen för koden.
export const getReflections = (scenarioId) =>
  sendAsPlayer(`/scenarios/${scenarioId}/reflections`, 'GET')

// fields = { intent, beliefs: [{ actor_id, text }], surprise }
export const saveReflection = (scenarioId, actorId, fields) =>
  sendAsPlayer(`/scenarios/${scenarioId}/reflections/${actorId}`, 'PUT', fields)

// Bara ett nummer som ökar när något har ändrats.
export const getRevision = (id) => send(`/scenarios/${id}/revision`, 'GET')

// Visar dragets handlingar för alla, när alla aktörer har lagt sina.
export const revealActions = (scenarioId) =>
  request(`/scenarios/${scenarioId}/reveal-actions`, 'POST')

// En bekräftad markör syns för alla, en dold bara för spelledaren och ägaren.
export const confirmToken = (tokenId) => request(`/tokens/${tokenId}/confirm`, 'POST')
export const hideToken = (tokenId) => request(`/tokens/${tokenId}/hide`, 'POST')

// Taktiska ritningar på kartan (pilar, spärrlinjer, områden och kryss).
export const createAnnotation = (scenarioId, annotation) =>
  request(`/scenarios/${scenarioId}/annotations`, 'POST', annotation)
export const deleteAnnotation = (annotationId) => request(`/annotations/${annotationId}`, 'DELETE')
export const clearAnnotations = (scenarioId) =>
  request(`/scenarios/${scenarioId}/annotations`, 'DELETE')

// Bara från grundläge till fullt läge.
export const switchToFullMode = (scenarioId, reason) =>
  request(`/scenarios/${scenarioId}/full-mode`, 'POST', { reason })

export const revealGoals = (scenarioId) =>
  request(`/scenarios/${scenarioId}/reveal-goals`, 'POST')

// goalResult är 'uppnått', 'delvis', 'inte' eller null.
export const updateGoalResult = (actorId, goalResult) =>
  request(`/actors/${actorId}`, 'PATCH', { goal_result: goalResult })

export const createScenario = (scenario) => request('/scenarios', 'POST', scenario)

// Mallarna på startsidan. En mall är orörd, och varje start ger en ny omgång.
export const getTemplates = () => request('/templates')
// withMap false: gruppen har en egen karta i rummet. mode null: mallens förval.
export const startTemplate = (key, { withMap = true, mode = null } = {}) =>
  request(`/templates/${key}/start`, 'POST', { with_map: withMap, mode })
export const deleteTemplate = (key) => request(`/templates/${key}`, 'DELETE')
export const getTemplatePackage = (key) => request(`/templates/${key}/package`)
// Hur ofta spelledaren höll med AI-rådgivaren, och bedömningarna bakom siffrorna.
export const getAdvisorStats = (key) => request(`/templates/${key}/advisor-stats`)
export const getJudgments = (key) => request(`/templates/${key}/advisor-export`)

// Kartorna som ett underlag kan välja mellan, med platserna på varje karta.
export const getMapTemplates = () => request('/map-templates')

// Laddar upp en egen kartbild (PNG, JPG eller WebP, högst 5 MB).
export const uploadMapImage = (file) => requestWithCode('/map-images', 'POST', file)

// Hur ett underlag tolkas. Inget sparas. mapId byter karta, null = ingen karta i appen och
// undefined = det som står i underlaget.
export const previewImport = (file, mapId) =>
  requestWithCode(
    `/scenarios/import/preview${mapId === undefined ? '' : `?map=${mapId ?? 'ingen'}`}`,
    'POST',
    file,
  )

// file är ett ifyllt underlag (text) eller en exporterad fil (JSON) och blir en mall. Svaret 409
// betyder att titeln är upptagen. Det går inte att gå förbi, så request används inte här.
export const importScenario = (file) => requestWithCode('/scenarios/import', 'POST', file)
// Skriver över en egen mall. Startade omgångar ändras inte.
export const updateTemplate = (key, file) => requestWithCode(`/templates/${key}`, 'PUT', file)

// En textmall från frontend/public/mallar.
export async function getTemplate(name) {
  const response = await fetch(`/mallar/${name}`)
  if (!response.ok) throw new Error('Mallen gick inte att hämta')
  return response.text()
}

// Scenariots startläge, med de dolda målen. Bara för spelledaren.
export const getPackage = (scenarioId) => request(`/scenarios/${scenarioId}/package`)

// Säkerhetskopia av hela den spelade omgången, utan åtkomstkoder. Bara för spelledaren.
export const getRunBackup = (scenarioId) => request(`/scenarios/${scenarioId}/backup`)
export const restoreRunBackup = (file) => requestWithCode('/scenarios/restore', 'POST', file)

export const createActor = (scenarioId, actor) =>
  request(`/scenarios/${scenarioId}/actors`, 'POST', actor)

// En improviserad markör. token = { label, actor_id, x, y, confirmed, reason }.
export const createToken = (scenarioId, token) =>
  request(`/scenarios/${scenarioId}/tokens`, 'POST', token)

// Med draw dras kortet direkt. Då krävs en motivering i reason.
export const createCard = (scenarioId, card) =>
  request(`/scenarios/${scenarioId}/cards`, 'POST', card)

// Spelledarhändelse. event = { text, fact, indicator_id, delta, reason }, där null betyder inget.
export const createEvent = (scenarioId, event) =>
  request(`/scenarios/${scenarioId}/events`, 'POST', event)

export const createCapability = (scenarioId, actorId, capability) =>
  request(`/scenarios/${scenarioId}/actors/${actorId}/capabilities`, 'POST', capability)

export const createAction = (scenarioId, action) =>
  request(`/scenarios/${scenarioId}/actions`, 'POST', action)

// Spelledaren tar bort ett motargument som en spelare har skrivit.
export const deleteCounter = (id) => request(`/counters/${id}`, 'DELETE')

export const updateAction = (actionId, changes) => request(`/actions/${actionId}`, 'PUT', changes)

// strong = { strong_pro, strong_counter, capability_ids }, och vid ett ingrepp även
// gm_adjustment eller forced_outcome med decision_reason. Servern räknar och slår tärningen,
// om inte own_roll finns: summan av gruppens egna tärningar.
export const adjudicateAction = (actionId, strong) =>
  request(`/actions/${actionId}/adjudicate`, 'POST', strong)

// Låser bedömningen och visar siffran för alla före slaget. Samma fält som adjudicateAction.
export const lockAssessment = (actionId, strong) =>
  request(`/actions/${actionId}/assessment`, 'POST', strong)
export const unlockAssessment = (actionId) =>
  request(`/actions/${actionId}/assessment`, 'DELETE')

// Tar bort avgörandet och ger tillbaka korten. Bara i det aktuella draget.
export const reopenAction = (actionId, reason) =>
  request(`/actions/${actionId}/reopen`, 'POST', { reason })

// Ger tillbaka den senaste användningen av ett förmågekort.
export const restoreCapability = (capabilityId, reason) =>
  request(`/capabilities/${capabilityId}/restore-use`, 'POST', { reason })

// Modellen, priserna, underlaget och vad AI:n har kostat. changes är { model, background, criteria },
// bara det som ska ändras.
export const getAiStatus = (scenarioId) => request(`/scenarios/${scenarioId}/ai`)
export const updateAi = (scenarioId, changes) =>
  request(`/scenarios/${scenarioId}/ai`, 'PATCH', changes)

// AI-analysen av en avslutad omgång. Delarna sparas och kommer sedan med i getAiStatus.
// changes är text eller status.
export const createAnalysis = (scenarioId) =>
  request(`/scenarios/${scenarioId}/ai-analysis`, 'POST')
export const updateAnalysis = (partId, changes) =>
  request(`/ai-analyses/${partId}`, 'PATCH', changes)

// AI-hjälpen i Nytt scenario: priserna, fylla i det tomma, och skapa kort och karta. Inget sparas.
// AI:n i hela appen: { has_key, enabled, locked, off_reason, can_save_key }. Nyckeln skickas bara åt ett håll.
export const getAiSettings = () => request('/settings/ai')
// changes kan innehålla enabled och api_key (tom text tar bort nyckeln)
export const updateAiSettings = (changes) => request('/settings/ai', 'PATCH', changes)

export const getAiSetup = () => request('/ai')
export const fillSketch = (draft) => request('/ai/sketch', 'POST', draft)
export const suggestMap = (draft) => request('/ai/map', 'POST', draft)
export const createDetails = (draft) => request('/ai/details', 'POST', draft)

// AI-rådgivarens förslag. Det påverkar inget slag.
export const getAdvice = (actionId) => request(`/actions/${actionId}/advice`, 'POST')

// AI:ns utkast till vad som hände. Det sparas först när spelledaren väljer det.
export const getNarrativeDraft = (actionId) =>
  request(`/actions/${actionId}/narrative-draft`, 'POST')

// Lägger tillbaka ett kort i leken, innan något i draget är avgjort.
export const returnCard = (cardId) => request(`/cards/${cardId}/return`, 'POST')

// insight = { kind, text, action_id }. action_id är null när den gäller hela draget.
export const createInsight = (scenarioId, insight) =>
  request(`/scenarios/${scenarioId}/insights`, 'POST', insight)

// changes = { kind, text }
export const updateInsight = (insightId, changes) =>
  request(`/insights/${insightId}`, 'PATCH', changes)

export const deleteInsight = (insightId) => request(`/insights/${insightId}`, 'DELETE')

// Spelledarens egna anteckningar. Servern skickar dem bara till spelledaren.
export const createNote = (scenarioId, text) =>
  request(`/scenarios/${scenarioId}/notes`, 'POST', { text })

export const updateNote = (noteId, text) => request(`/notes/${noteId}`, 'PATCH', { text })

export const deleteNote = (noteId) => request(`/notes/${noteId}`, 'DELETE')

// fact = { text, source_action_id }. source_action_id är null när spelledaren lägger till det.
export const createFact = (scenarioId, fact) =>
  request(`/scenarios/${scenarioId}/facts`, 'POST', fact)

// actionId är handlingen som gjorde att faktumet inte gäller längre, eller null.
export const revokeFact = (factId, actionId) =>
  request(`/facts/${factId}/revoke`, 'POST', { action_id: actionId })

// Faktumet gäller igen. Bara om det upphävdes i det aktuella draget.
export const restoreFact = (factId) => request(`/facts/${factId}/restore`, 'POST')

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

// Tar bort omgången för gott. Mallen finns kvar.
export const deleteScenario = (scenarioId) => request(`/scenarios/${scenarioId}`, 'DELETE')

// Börjar om från drag 1. Går inte att ångra.
export const resetScenario = (scenarioId) => request(`/scenarios/${scenarioId}/reset`, 'POST')

export const nextTurn = (scenarioId, body) =>
  request(`/scenarios/${scenarioId}/next-turn`, 'POST', body)

export const updateScenario = (scenarioId, changes) =>
  request(`/scenarios/${scenarioId}`, 'PATCH', changes)

export const getReport = (scenarioId) => requestAsGm(`/scenarios/${scenarioId}/report`)

export const excludeReflection = (id, excluded) =>
  request(`/reflections/${id}`, 'PATCH', { excluded })

// item = { text, owner_role, priority, turns } och kanske insight_id, eller analysis_id och lesson.
export const createActionItem = (scenarioId, item) =>
  request(`/scenarios/${scenarioId}/action-items`, 'POST', item)
export const updateActionItem = (id, item) => request(`/action-items/${id}`, 'PATCH', item)
export const deleteActionItem = (id) => request(`/action-items/${id}`, 'DELETE')
export const getActionItemsFile = (scenarioId) =>
  requestWithCode(`/scenarios/${scenarioId}/action-items.csv`, 'GET', undefined, (response) =>
    response.blob(),
  )

// Efterhandsanalysen som bilder. include är källorna som ska med, ending är 'pptx' eller 'md'.
export const getDeck = (scenarioId, include = 'data') =>
  request(`/scenarios/${scenarioId}/deck?include=${include}`)
export const getDeckFile = (scenarioId, ending, include = 'data') =>
  requestWithCode(
    `/scenarios/${scenarioId}/deck.${ending}?include=${include}`,
    'GET',
    undefined,
    (response) => response.blob(),
  )

// position = { x, y } i procent av kartans storlek, och action_id om flytten hör till en handling.
export const updateToken = (tokenId, position) => request(`/tokens/${tokenId}`, 'PATCH', position)

export const drawCard = (scenarioId) => request(`/scenarios/${scenarioId}/draw-card`, 'POST')

// läsbar guide för första spelet och utskriftsvänligt spelarblad (aldrig dolda mål eller koder)
export const getFirstGameGuide = () => send('/guides/first-game', 'GET')
export const getPlayerSheet = (scenarioId) => send(`/scenarios/${scenarioId}/player-sheet`, 'GET')
