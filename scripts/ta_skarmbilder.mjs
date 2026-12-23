// Tar om alla skärmbilder i screenshots/ med samma scenario, samma storlekar och samma spelade drag.
//
//   cd frontend && npm run build && cd ..
//   node scripts/ta_skarmbilder.mjs [mapp]
//
// Startar en egen server med en tillfällig databas och .env, så att backend/wargame.db och backend/.env
// aldrig rörs. AI:n är påslagen med en påhittad nyckel för att knapparna ska synas, men varje anrop till
// Claude stoppas i servern, så att inget kostar. Bilden av AI-analysen tas inte om, eftersom den behöver
// en riktig analys. Utan mapp sparas bilderna i screenshots/.
import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const OUT = path.resolve(process.argv[2] ?? path.join(ROOT, 'screenshots'))
const PORT = 8176
const BASE = `http://127.0.0.1:${PORT}`
const GM = 'skarmbilder-spelledare-1234'
const { chromium } = createRequire(path.join(ROOT, 'frontend', 'package.json'))('@playwright/test')

const DESKTOP = { width: 1440, height: 900 }
const MOBILE = { width: 390, height: 844 }

// Servern: som frontend/e2e/server.py, men med AI:n på och ett stopp för alla anrop till Claude.
const SERVER = `
import os, shutil, sys, tempfile, atexit
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root / "backend"))
temp = Path(tempfile.mkdtemp(prefix="krigsspelsledaren-bilder-"))
atexit.register(lambda: shutil.rmtree(temp, ignore_errors=True))
(temp / ".env").write_text("GM_CODE=${GM}\\nANTHROPIC_API_KEY=sk-ant-skarmbilder-ingen-riktig-nyckel\\n", encoding="utf-8")
os.environ.pop("KRISMATRIS_AI", None)
import anthropic
def no_calls(*args, **kwargs):
    raise RuntimeError("Inga anrop till Claude när skärmbilderna tas")
anthropic.Anthropic = no_calls
import db, settings
db.DB_PATH = temp / "bilder.db"
settings.ENV_PATH = temp / ".env"
import main, uvicorn
uvicorn.run(main.app, host="127.0.0.1", port=${PORT}, log_level="warning")
`

function findPython() {
  for (const candidate of ['backend/.venv/Scripts/python.exe', 'backend/.venv/bin/python']) {
    if (fs.existsSync(path.join(ROOT, candidate))) return path.join(ROOT, candidate)
  }
  return 'python'
}

async function startServer() {
  if (!fs.existsSync(path.join(ROOT, 'frontend', 'dist', 'index.html'))) {
    throw new Error('frontend/dist saknas. Kör npm run build i frontend först.')
  }
  const server = spawn(findPython(), ['-c', SERVER, ROOT], {
    cwd: path.join(ROOT, 'backend'),
    env: { ...process.env, PYTHONUTF8: '1' },
    stdio: ['ignore', 'inherit', 'inherit'],
  })
  for (let i = 0; i < 100; i++) {
    try {
      if ((await fetch(`${BASE}/api/health`)).ok) return server
    } catch {
      // servern har inte startat än
    }
    await new Promise((resolve) => setTimeout(resolve, 200))
  }
  server.kill()
  throw new Error('Servern startade inte')
}

async function api(method, url, data, code = GM) {
  const raw = data instanceof Uint8Array
  const response = await fetch(BASE + url, {
    method,
    headers: { 'X-Access-Code': code, ...(raw ? {} : { 'Content-Type': 'application/json' }) },
    body: data === undefined ? undefined : raw ? data : JSON.stringify(data),
  })
  const text = await response.text()
  if (!response.ok) throw new Error(`${method} ${url} -> ${response.status}: ${text}`)
  return text ? JSON.parse(text) : null
}

const problems = []
async function newPage(browser, viewport, code, label) {
  const context = await browser.newContext({ viewport, deviceScaleFactor: 1, locale: 'sv-SE' })
  // Bilderna ska inte visa datorns riktiga adress i nätverket.
  await context.route('**/api/network', (route) =>
    route.fulfill({ json: { addresses: ['192.168.0.10'], local_only: false } }),
  )
  const page = await context.newPage()
  page.on('pageerror', (error) => problems.push(`${label}: ${error.message}`))
  page.on('console', (message) => {
    if (message.type() === 'error') problems.push(`${label}: ${message.text()}`)
  })
  if (code) {
    await page.goto(`${BASE}/#/start/${code}`)
    await page.getByRole('heading', { name: 'Mallar' }).waitFor()
  }
  return page
}

// Sparar en bild. target är sidan, en locator eller en ruta { x, y, width, height }.
async function save(name, page, target) {
  await page.waitForTimeout(500)
  await page.evaluate(() => document.fonts.ready)
  const file = path.join(OUT, name)
  if (!target) await page.screenshot({ path: file })
  else if (typeof target.screenshot === 'function') await target.screenshot({ path: file })
  else await page.screenshot({ path: file, clip: target, fullPage: true })
  saved.push(file)
  console.log('sparad', name)
}

// Komprimerar bilderna med Pillow, som redan finns i backend: 256 färger räcker för skärmbilder av appen.
const saved = []
function compress() {
  const code = `
import sys
from PIL import Image
for path in sys.argv[1:]:
    image = Image.open(path).convert("RGB")
    image.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
`
  const result = spawnSync(findPython(), ['-c', code, ...saved], { stdio: 'inherit' })
  if (result.status !== 0) throw new Error('Bilderna gick inte att komprimera')
}

// Var en locator står på sidan (inte i fönstret).
async function onPage(locator) {
  const box = await locator.boundingBox()
  const scrollY = await locator.page().evaluate(() => window.scrollY)
  return { ...box, y: box.y + scrollY }
}

// Rutan runt en locator, med lite luft.
async function around(locator, space = 16) {
  const box = await onPage(locator)
  return {
    x: Math.max(0, box.x - space),
    y: Math.max(0, box.y - space),
    width: box.width + 2 * space,
    height: box.height + 2 * space,
  }
}

// Hela sidans bredd, från överkanten av first till underkanten av last.
async function between(page, first, last, space = 24) {
  const top = await onPage(first)
  const bottom = await onPage(last)
  const width = page.viewportSize().width
  return { x: 0, y: Math.max(0, top.y - space), width, height: bottom.y + bottom.height - top.y + 2 * space }
}

// ---------------------------------------------------------------------------------------------
// Spelet i bilderna: Stormen över Västerö i fullt läge. Drag 1 är spelat, drag 2 spelas medan
// bilderna tas. Slagen är bestämda (own_roll), så att bilderna blir likadana varje gång.

const KOMMUN = 0
const KRAFT = 1
const REDAKTION = 2
const OKAND = 3

const TURN_1 = [
  {
    actor: KOMMUN,
    description: 'Informerar om läget på webben, i lokalradion och på anslagstavlor i Centralorten',
    desired_result: 'Invånarna vet var de får hjälp och litar på kommunens besked',
    pro_arguments: 'Krisledningen är samlad i Centralorten och kan ge samma besked i alla kanaler',
    counter_arguments: 'Mobilnätet är osäkert i Norra byarna, så alla nås inte',
    with: KRAFT,
    strong: [1, 1],
    roll: 9,
    narrative: 'Beskedet når ut samma kväll. Köerna vid bensinstationen kortas och oron i Centralorten minskar.',
  },
  {
    actor: KRAFT,
    description: 'Skickar Reparationslag 1 till matningen mot Centralorten',
    desired_result: 'Vårdcentralen och kommunhuset har ström igen',
    pro_arguments: 'Laget står redan vid Kraftstationen och har kommunens prioriteringslista',
    counter_arguments: 'Stormen pågår fortfarande, och arbete på ledningar är farligt i vinden',
    with: KOMMUN,
    strong: [1, 1],
    roll: 6,
    narrative: 'Matningen till Centralorten är tillbaka efter fyra timmar, men laget får lämna Norra byarna.',
  },
  {
    actor: REDAKTION,
    description: 'Skickar reportern till bron för att granska ryktet om sprickor',
    desired_result: 'Invånarna får bilder som visar hur bron ser ut',
    pro_arguments: 'Reportern är redan i Centralorten, nära bron',
    counter_arguments: 'Vägen ned mot bron är blockerad av nedfallna träd',
    strong: [1, 1],
    roll: 6,
    narrative: 'Reportern kommer inte fram före mörkret. Ryktet får stå oemotsagt över natten.',
  },
  {
    actor: OKAND,
    description: 'Sprider en manipulerad bild som ska visa en spricka i bron',
    desired_result: 'Panik, köer till fastlandet och minskat förtroende för kommunen',
    pro_arguments: 'Oron är redan hög, och bilden liknar en riktig bild från förra vintern',
    counter_arguments: 'Lokalredaktionen kan granska bilden och visa originalet',
    strong: [2, 1],
    roll: 8,
    narrative: 'Bilden delas tusentals gånger under natten. Bilköer bildas vid bron före gryningen.',
  },
]

const TURN_2 = [
  {
    actor: KOMMUN,
    description: 'Stänger inte bron, men sätter ut personal som visar trafiken förbi den skadade delen av vägen',
    desired_result: 'Trafiken flyter och ryktet om bron tappar fäste',
    pro_arguments: 'Lokalredaktionens bilder från i morse visar en hel bro, och vi kan peka på dem',
    with: REDAKTION,
    strong: [1, 1],
    roll: 6,
    narrative: 'Trafiken flyter igen före lunch, men personalen behövs också vid trygghetspunkten i skolan.',
  },
  {
    actor: KRAFT,
    description: 'Flyttar Reparationslag 2 från Hamnen till Norra byarna',
    desired_result: 'Norra byarna har ström före kvällen',
    pro_arguments: 'Hamnen har reservkraft i två dygn till, och vägen norrut är röjd',
    strong: [1, 1],
    roll: 9,
    narrative: 'Laget når fram, och de första gårdarna i Norra byarna får ström vid tretiden.',
  },
  {
    actor: REDAKTION,
    description: 'Publicerar bilder och film från bron tillsammans med originalet till den manipulerade bilden',
    desired_result: 'Ryktet om bron avfärdas och förtroendet för kommunen ökar',
    pro_arguments: 'Reportern är på plats i gryningen, och originalbilden finns i tidningens arkiv',
    with: KOMMUN,
    strong: [2, 0],
    roll: 7,
    narrative: 'Filmen sprids snabbt. Flera som delade bilden tar bort sina inlägg.',
  },
  {
    actor: OKAND,
    description: 'Påstår att kommunen döljer att vårdcentralens reservaggregat inte fungerar',
    desired_result: 'Oron flyttar från bron till vården',
    pro_arguments: 'Det finns ett äkta servicemejl som kan klippas så att det ser ut som en mörkläggning',
    strong: [1, 1],
    roll: 4,
    narrative: 'Påståendet får liten spridning när strömmen redan är tillbaka i Centralorten.',
  },
]

const COUNTERS = [
  { actor: REDAKTION, against: KOMMUN, text: 'Personalen vid bron saknas på trygghetspunkten i skolan' },
  { actor: OKAND, against: KOMMUN, text: 'Den som redan har sett bilden tror inte på personalen' },
  { actor: KOMMUN, against: OKAND, text: 'Servicemejlet är daterat förra året och går att visa i sin helhet' },
]

const zoneCenter = (scenario, name) => {
  const zone = scenario.zones.find((z) => z.name === name)
  return [(zone.left + zone.right) / 2, (zone.top + zone.bottom) / 2]
}
const actorId = (scenario, index) => scenario.actors[index].id
const playerCode = (invites, scenario, index) =>
  invites.find((invite) => invite.actor_id === actorId(scenario, index)).path.replace('/#/spela/', '')

// Drar kort tills ett kort med rätt titel kommer upp.
async function drawCard(id, title) {
  for (let i = 0; i < 300; i++) {
    const card = await api('POST', `/api/scenarios/${id}/draw-card`)
    if (card.title === title) return card
    await api('POST', `/api/cards/${card.id}/return`)
  }
  throw new Error(`Kortet ${title} kom aldrig upp`)
}

async function submitActions(id, scenario, invites, plan) {
  const ids = []
  for (const action of plan) {
    const created = await api(
      'POST',
      `/api/scenarios/${id}/actions`,
      {
        actor_id: actorId(scenario, action.actor),
        description: action.description,
        desired_result: action.desired_result,
        pro_arguments: action.pro_arguments,
        ...(action.with !== undefined && { coordinated_with_actor_id: actorId(scenario, action.with) }),
      },
      playerCode(invites, scenario, action.actor),
    )
    ids.push(created.id)
  }
  return ids
}

async function decide(ids, plan, index) {
  const action = plan[index]
  const mutual = action.with !== undefined && plan.some((a) => a.actor === action.with && a.with === action.actor)
  await api('POST', `/api/actions/${ids[index]}/adjudicate`, {
    strong_pro: action.strong[0],
    strong_counter: action.strong[1],
    coordination_bonus: mutual,
    own_roll: action.roll,
  })
  await api('PUT', `/api/actions/${ids[index]}`, { narrative: action.narrative })
}

// Drag 1, helt spelat: samordning, motargument, fakta, indikatorer, en flyttad markör och ritningar.
async function playTurnOne(id, invites) {
  const scenario = await api('GET', `/api/scenarios/${id}`)
  await api('PATCH', `/api/scenarios/${id}`, { turn_label: 'Lördag kl. 10–14' })
  await drawCard(id, 'Viralt filmklipp')
  const plan = TURN_1
  const ids = await submitActions(id, scenario, invites, plan)
  for (let i = 0; i < ids.length; i++) {
    await api('PUT', `/api/actions/${ids[i]}`, { counter_arguments: plan[i].counter_arguments })
  }
  await api('POST', `/api/scenarios/${id}/reveal-actions`)
  for (let i = 0; i < ids.length; i++) await decide(ids, plan, i)
  const indicators = Object.fromEntries(scenario.indicators.map((i) => [i.name, i.id]))
  await api('POST', `/api/scenarios/${id}/facts`, { text: 'Kommunens besked når ut i Centralorten', source_action_id: ids[0] })
  await api('POST', `/api/scenarios/${id}/facts`, { text: 'Centralorten har ström', source_action_id: ids[1] })
  await api('POST', `/api/indicators/${indicators['Förtroende för kommunen']}/changes`, { delta: 1, reason: 'Samma besked i alla kanaler', action_id: ids[0] })
  await api('POST', `/api/indicators/${indicators['Elförsörjning']}/changes`, { delta: 1, reason: 'Centralorten har ström igen', action_id: ids[1] })
  await api('POST', `/api/indicators/${indicators['Oro bland invånarna']}/changes`, { delta: 2, reason: 'Den manipulerade bilden sprids över hela ön', action_id: ids[3] })
  const repair = scenario.tokens.find((t) => t.label === 'Reparationslag 1')
  await api('PATCH', `/api/tokens/${repair.id}`, { x: 56, y: 63, action_id: ids[1] })
  const [bx, by] = zoneCenter(scenario, 'Bron')
  const [kx, ky] = zoneCenter(scenario, 'Kraftstationen')
  await api('POST', `/api/scenarios/${id}/annotations`, { kind: 'circle', x1: 40, y1: 25, x2: 46, y2: 25, color: '#ef4444', label: 'Strömlöst' })
  await api('POST', `/api/scenarios/${id}/annotations`, { kind: 'line', x1: bx - 6, y1: by - 3, x2: bx + 6, y2: by + 3, color: '#f59e0b', label: 'Kö' })
  await api('POST', `/api/scenarios/${id}/annotations`, { kind: 'arrow', x1: kx, y1: ky, x2: 43, y2: 55, color: '#22c55e', label: 'Matning' })
  await api('POST', `/api/scenarios/${id}/insights`, { kind: 'risk', text: 'Ett rykte sprids snabbare än kommunens besked när mobilnätet är osäkert', action_id: ids[3] })
  await api('POST', `/api/scenarios/${id}/insights`, { kind: 'insikt', text: 'Kommunen och Kraftbolaget vann tid på att prioritera samma platser', action_id: ids[0] })
  await api('POST', `/api/scenarios/${id}/next-turn`, { turn_label: 'Lördag kl. 14–18' })
}

// ---------------------------------------------------------------------------------------------
// Bilderna, i den ordning de tas.

async function homeShots(browser) {
  const page = await newPage(browser, DESKTOP, GM, 'startsida')
  await save('startsida.png', page)
  await page.getByRole('button', { name: 'Stormen över Västerö', exact: true }).click()
  const custom = page.getByRole('button', { name: 'Anpassa som eget scenario' })
  await save('mallar.png', page, await between(page, page.getByRole('heading', { name: 'Mallar' }), custom))
  await page.context().close()
}

// Ett öppet kort för en egen mall: Västerö sparad under ett eget namn.
async function ownTemplateShot(browser) {
  const pkg = await api('GET', '/api/templates/vastero/package')
  pkg.title = 'Stormen över Västerö, vår version'
  await api('POST', '/api/scenarios/import', new TextEncoder().encode(JSON.stringify(pkg)))
  const page = await newPage(browser, DESKTOP, GM, 'egen mall')
  const card = page.getByRole('button', { name: pkg.title, exact: true })
  await card.click()
  await page.getByRole('button', { name: 'Ta bort mall' }).waitFor()
  await save('egen-mall.png', page, await around(page.locator('li').filter({ has: card }), 20))
  await page.context().close()
}

// Nytt scenario: steg 2 med kartorna, och indikatorerna i steg 4 med Gör om med AI öppet.
async function setupShots(browser) {
  const page = await newPage(browser, DESKTOP, GM, 'nytt scenario')
  await page.goto(`${BASE}/#/nytt`)
  await page.getByLabel('Titel').fill('Strejk i Sundvik')
  await page.getByRole('button', { name: 'Nästa: Karta' }).click()
  await page.getByText('Egen kartbild').first().waitFor()
  const maps = page.getByRole('heading', { name: 'Karta', exact: true })
  await save('nytt-scenario.png', page, await between(page, maps, page.getByText('Ingen karta').last()))
  await page.getByRole('button', { name: 'Nästa: Aktörer' }).click()
  await page.locator('label').filter({ hasText: /^2$/ }).click()
  for (const [index, name] of ['Sundviks kommun', 'Fackförbundet'].entries()) {
    await page.locator(`section[aria-label="Aktör ${index + 1}"] input`).first().fill(name)
  }
  await page.getByRole('button', { name: 'Nästa: Detaljer' }).click()
  await page.getByRole('button', { name: 'Ny indikator' }).click()
  await page.getByLabel('Vad mäts?').fill('Sjukhusets försörjning')
  await page.getByLabel('Beskrivning').fill('Hur länge bränsle och mediciner räcker')
  await page.getByRole('button', { name: 'Gör om med AI: indikatorer' }).click()
  await page.getByLabel('Vad ska bli annorlunda').fill('Mer om sjukvården')
  const section = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Indikatorer', exact: true }) }).last()
  await save('nytt-scenario-detaljer.png', page, await around(section, 20))
  await page.context().close()
}

// Granskningen före import, med det ifyllda exemplet.
async function importShot(browser) {
  const page = await newPage(browser, DESKTOP, GM, 'import')
  await page.getByRole('button', { name: 'Importera scenario' }).first().click()
  const text = fs.readFileSync(path.join(ROOT, 'frontend', 'public', 'mallar', 'exempel.txt'), 'utf-8')
  await page.getByLabel('Ifyllt underlag').fill(text)
  await page.getByRole('button', { name: 'Granska underlaget' }).click()
  const change = page.getByRole('button', { name: 'Byt karta' })
  await change.waitFor()
  await save('granskning.png', page, await between(page, page.getByRole('heading', { name: 'Granska före import' }), change))
  await page.context().close()
}

const PROJECTOR = { width: 1920, height: 1080 }

async function openGame(browser, id) {
  const page = await newPage(browser, DESKTOP, GM, 'spelledare')
  await page.goto(`${BASE}/#/scenarios/${id}`)
  await page.getByRole('region', { name: 'Aktörer' }).waitFor()
  return page
}

async function openPlayer(browser, viewport, path, label) {
  const page = await newPage(browser, viewport, null, label)
  await page.goto(BASE + path)
  await page.waitForLoadState('networkidle')
  return page
}

// Drag 2, steg för steg, med bilder av spelledarvyn, spelarna, sekreteraren och projektorn.
async function playTurnTwo(browser, id, invites) {
  const scenario = await api('GET', `/api/scenarios/${id}`)
  const plan = TURN_2
  await api('PATCH', `/api/scenarios/${id}`, { timer_action: 'start', timer_seconds: 600 })
  await drawCard(id, 'Förstärkning från fastlandet')
  const gm = await openGame(browser, id)
  await save('steg1-laget.png', gm)

  // Spelarna skriver.
  const kommun = invites.find((i) => i.actor_id === actorId(scenario, KOMMUN))
  const phone = await openPlayer(browser, MOBILE, kommun.path, 'mobil')
  await phone.getByLabel(/^Handling/).fill(plan[KOMMUN].description)
  await phone.getByLabel(/^Önskat resultat/).fill(plan[KOMMUN].desired_result)
  await phone.getByLabel(/^Argument för/).fill(plan[KOMMUN].pro_arguments)
  await phone.getByLabel(/^Handling/).scrollIntoViewIfNeeded()
  await save('mobil-handling.png', phone)
  const kraft = invites.find((i) => i.actor_id === actorId(scenario, KRAFT))
  const desk = await openPlayer(browser, { width: DESKTOP.width, height: 1100 }, kraft.path, 'spelare')
  await desk.getByLabel(/^Handling/).fill(plan[KRAFT].description)
  await desk.getByLabel(/^Önskat resultat/).fill(plan[KRAFT].desired_result)
  await desk.evaluate(() => window.scrollTo(0, 0))
  await save('spelarvy.png', desk)
  await desk.context().close()
  // Två har lämnat in, två skriver fortfarande.
  const ids = await submitActions(id, scenario, invites, plan.slice(0, 2))
  await gm.getByRole('button', { name: 'Till handlingarna' }).click()
  await gm.getByRole('heading', { name: /handlingar/i }).first().waitFor()
  await gm.waitForTimeout(3500)
  await save('steg2-handlingar.png', gm)
  ids.push(...(await submitActions(id, scenario, invites, plan.slice(2))))

  // Spelledaren bjuder in och visar handlingarna.
  await gm.getByRole('button', { name: 'Bjud in spelare' }).click()
  const dialog = gm.getByRole('dialog', { name: 'Bjud in spelare' })
  await dialog.getByText('Flera i laget? Visa läslänk').first().click()
  await gm.setViewportSize({ width: DESKTOP.width, height: 1500 })
  const box = await onPage(dialog)
  const last = await onPage(dialog.getByRole('button', { name: 'QR-kod: Sekreterare' }).last())
  await save('bjud-in.png', gm, { x: box.x, y: box.y, width: box.width, height: last.y + last.height + 28 - box.y })
  await gm.setViewportSize(DESKTOP)
  await dialog.getByRole('button', { name: 'Stäng' }).click()
  await gm.getByRole('button', { name: 'Visa handlingarna för alla' }).click()
  await gm.getByRole('button', { name: 'Bekräfta: Visa handlingarna för alla' }).click()
  await gm.getByRole('heading', { name: 'Vad talar emot?' }).waitFor()
  for (const counter of COUNTERS) {
    await api(
      'POST',
      `/api/actions/${ids[counter.against]}/counters`,
      { text: counter.text },
      playerCode(invites, scenario, counter.actor),
    )
  }
  await gm.waitForTimeout(3500) // spelledarvyn hämtar motargumenten
  await save('steg3-motargument.png', gm)

  const reporter = invites.find((i) => i.actor_id === actorId(scenario, REDAKTION))
  const second = await openPlayer(browser, MOBILE, reporter.path, 'mobil 2')
  await second.getByRole('button', { name: 'Skriv motargument' }).first().click()
  await second.getByLabel(/Vad talar emot/).fill('Hamnen behöver reservkraften om stormen drar in igen i kväll')
  await second.getByLabel(/Vad talar emot/).scrollIntoViewIfNeeded()
  await save('mobil-motargument.png', second)
  await second.context().close()

  // Avgör: kommunens samordnade handling.
  await gm.getByRole('button', { name: 'Börja avgöra' }).click()
  const panel = gm.locator('[data-actor-panel]:not([hidden])')
  await panel.getByLabel('Antal starka argument för').fill('1')
  await panel.getByLabel('Antal starka motargument').fill('1')
  await panel.getByText(/Godkänn samordning med/).click()
  await save('steg4-avgor.png', gm)

  const scribe = await api('GET', `/api/scenarios/${id}/scribe-invite`)
  const scribePage = await openPlayer(browser, { width: DESKTOP.width, height: 1100 }, scribe.path, 'sekreterare')
  await save('sekreterare.png', scribePage)
  await scribePage.context().close()

  await decide(ids, plan, KOMMUN)
  const projector = await openPlayer(browser, PROJECTOR, `/#/scenarios/${id}/projektor`, 'projektor')
  await projector.getByRole('button', { name: 'Klicka för ljud' }).click()
  await save('projektor.png', projector)

  await gm.reload()
  await gm.getByRole('region', { name: 'Aktörer' }).getByRole('button', { name: /Västerö kommun/ }).click()
  const scale = gm.locator('[data-actor-panel]:not([hidden])').getByLabel('Utfallsskala i fullt läge')
  await scale.waitFor()
  await save('spelledarvy.png', gm)
  await scale.evaluate((element) => element.scrollIntoView({ block: 'center' }))
  await save('utfall.png', gm, await around(scale.locator('xpath=ancestor::div[contains(@class,"border-t")][1]'), 16))
  await phone.context().close()

  // Ingrip: en spelledarhändelse med ett nytt faktum och en ändrad indikator.
  await gm.getByRole('group', { name: 'Verktyg' }).getByRole('button', { name: /Ingrip/ }).click()
  const improvise = gm.getByRole('dialog', { name: 'Ingrip' })
  await improvise.getByRole('button', { name: 'Spelledarhändelse' }).click()
  await improvise.getByLabel('Vad händer?').fill('Länsstyrelsen meddelar att färjan till fastlandet ställs in i kväll')
  await improvise.getByLabel(/Nytt faktum/).fill('Färjan går inte i kväll')
  await improvise.getByLabel(/Ändra en indikator/).selectOption({ index: 3 })
  await improvise.getByLabel('Steg').selectOption({ label: '+1' })
  await improvise.getByLabel(/^Motivering/).fill('Gruppen behöver känna att ön är avskuren')
  await save('ingrip.png', gm, improvise)
  await improvise.getByRole('button', { name: /Spara|Lägg till/ }).last().click()
  await gm.waitForTimeout(500)

  // Resten av draget avgörs, och kartan och läget ändras.
  for (const index of [KRAFT, REDAKTION, OKAND]) await decide(ids, plan, index)
  const indicators = Object.fromEntries(scenario.indicators.map((i) => [i.name, i.id]))
  await api('POST', `/api/scenarios/${id}/facts`, { text: 'Norra byarna har delvis ström', source_action_id: ids[KRAFT] })
  await api('POST', `/api/indicators/${indicators['Elförsörjning']}/changes`, { delta: 2, reason: 'Norra byarna får ström', action_id: ids[KRAFT] })
  await api('POST', `/api/indicators/${indicators['Förtroende för kommunen']}/changes`, { delta: 1, reason: 'Filmen från bron visar att kommunen hade rätt', action_id: ids[REDAKTION] })
  await api('POST', `/api/indicators/${indicators['Oro bland invånarna']}/changes`, { delta: -2, reason: 'Ryktet om bron avfärdas', action_id: ids[REDAKTION] })
  const fresh = await api('GET', `/api/scenarios/${id}`)
  const repair = fresh.tokens.find((t) => t.label === 'Reparationslag 2')
  const [nx, ny] = zoneCenter(fresh, 'Norra byarna')
  await api('PATCH', `/api/tokens/${repair.id}`, { x: nx + 12, y: ny + 6, action_id: ids[KRAFT] })
  await api('POST', `/api/scenarios/${id}/annotations`, { kind: 'cross', x1: 71, y1: 41, x2: 71, y2: 41, color: '#ef4444', label: 'Vårdcentral' })
  await api('POST', `/api/scenarios/${id}/insights`, { kind: 'fråga', text: 'Vem äger beslutet att stänga bron, och hur snabbt kan det fattas?', action_id: ids[KOMMUN] })

  await gm.reload()
  await gm.getByRole('button', { name: 'Sammanfatta draget' }).click()
  await gm.getByRole('heading', { name: 'Det här hände i draget' }).waitFor()
  await save('steg5-klart.png', gm)

  await gm.getByRole('button', { name: 'Förstora' }).click()
  await gm.waitForTimeout(500)
  await save('karta.png', gm, await around(gm.locator('svg[role="img"]:visible').last(), 4))
  await gm.getByRole('button', { name: 'Förminska' }).click()
  await projector.getByRole('button', { name: 'Förstora' }).click()
  await save('projektor-karta.png', projector)
  await projector.context().close()
  return { gm, ids, scenario }
}

// En påhittad kustkarta, ritad i webbläsaren och uppladdad som egen kartbild.
const COAST_MAP = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000" viewBox="0 0 1600 1000">
  <rect width="1600" height="1000" fill="#9cc3d5"/>
  <path d="M0 0 H1100 C1040 140 1120 230 1010 330 C900 430 1030 520 960 640 C900 750 1010 860 940 1000 H0 Z" fill="#e8e2cf"/>
  <path d="M0 0 H1100 C1040 140 1120 230 1010 330 C900 430 1030 520 960 640 C900 750 1010 860 940 1000" fill="none" stroke="#7a9aa8" stroke-width="6"/>
  <g fill="#c8d8b0"><ellipse cx="260" cy="230" rx="190" ry="120"/><ellipse cx="420" cy="760" rx="230" ry="150"/></g>
  <path d="M60 520 C300 480 520 560 760 500 S 920 470 990 480" fill="none" stroke="#b9805a" stroke-width="12"/>
  <path d="M560 40 C590 260 520 420 600 560 S 640 860 600 980" fill="none" stroke="#b9805a" stroke-width="9"/>
  <path d="M120 900 C260 820 300 700 460 640" fill="none" stroke="#5b8fb0" stroke-width="10"/>
  <g fill="#8a7d6b"><rect x="640" y="430" width="70" height="50"/><rect x="725" y="440" width="50" height="40"/>
  <rect x="660" y="500" width="60" height="45"/><rect x="740" y="495" width="45" height="55"/>
  <rect x="200" y="300" width="40" height="30"/><rect x="420" y="740" width="50" height="35"/></g>
  <g fill="#3d4f5c" font-family="Segoe UI, sans-serif" font-size="34" font-weight="600">
  <text x="650" y="410">Sundvik</text><text x="170" y="200">Skogsbyn</text><text x="380" y="720">Ängen</text>
  <text x="1180" y="300" fill="#2f6a86" font-style="italic">Fjärden</text></g>
  <g stroke="#3d4f5c" stroke-width="5" fill="none"><path d="M990 470 h70 v30 h-70"/></g>
</svg>`

async function customMapShot(browser) {
  const draw = await newPage(browser, { width: 1600, height: 1000 }, null, 'kartbild')
  await draw.setContent(`<body style="margin:0">${COAST_MAP}</body>`)
  const image = await draw.screenshot({ type: 'png' })
  await draw.context().close()
  const uploaded = await api('POST', '/api/map-images', new Uint8Array(image))
  const actors = [
    ['Sundviks kommun', '#3b82f6'],
    ['Hamnbolaget', '#eab308'],
    ['Räddningstjänsten', '#22c55e'],
  ]
  const created = await api('POST', '/api/scenarios', {
    title: 'Oväder över Sundvik',
    question: 'Hur håller kommunen igång hamnen när vägen norrut är avstängd?',
    map_template: 'blank',
    map_image_id: uploaded.id,
    map_overlay: 'blank',
    mode: 'grund',
    actors: actors.map(([name, color], index) => ({ name, color, goal: 'Hålla Sundvik igång', x: 42 + index * 6, y: 46 + index * 4 })),
  })
  const projector = await openPlayer(browser, PROJECTOR, `/#/scenarios/${created.id}/projektor`, 'egen karta')
  await projector.getByRole('button', { name: 'Klicka för ljud' }).click()
  await projector.getByRole('button', { name: 'Förstora' }).click()
  await save('egen-karta.png', projector)
  await projector.context().close()
}

// Avslutningen och efterhandsanalysen.
async function finishShots(browser, id, invites, gm) {
  const scenario = await api('GET', `/api/scenarios/${id}`)
  await api('PATCH', `/api/scenarios/${id}`, { status: 'finished' })
  const answers = {
    [KOMMUN]: ['Hålla bron öppen och visa att kommunens besked gick att lita på', [KRAFT, 'Att de ville prioritera Centralorten'], 'Hur snabbt bilden av bron spreds'],
    [KRAFT]: ['Få tillbaka strömmen i Hamnen utan att det syntes', [KOMMUN, 'Att de bara brydde sig om förtroendet'], 'Att kommunen ville samordna redan i första draget'],
    [REDAKTION]: ['Vara först med en granskning av kommunen', [OKAND, 'Att få kommunen att stänga bron'], 'Att vi kom fram för sent i första draget'],
    [OKAND]: ['Få kommunen att stänga bron', [REDAKTION, 'Att de skulle granska kommunen hårt'], 'Att filmen från bron tog udden av allt'],
  }
  for (const [index, [intent, [about, belief], surprise]] of Object.entries(answers)) {
    await api(
      'PUT',
      `/api/scenarios/${id}/reflections/${actorId(scenario, Number(index))}`,
      { intent, beliefs: [{ actor_id: actorId(scenario, about), text: belief }], surprise },
      playerCode(invites, scenario, Number(index)),
    )
  }
  await api('POST', `/api/scenarios/${id}/reveal-goals`)
  const results = ['delvis', 'inte', 'uppnått', 'inte']
  for (const [index, result] of results.entries()) {
    await api('PATCH', `/api/actors/${actorId(scenario, index)}`, { goal_result: result })
  }
  await api('PATCH', `/api/scenarios/${id}`, {
    status: 'finished',
    conclusions:
      'Kommunen klarade elen men var sårbar för rykten. Ett gemensamt besked från kommunen och Kraftbolaget i första timmen gjorde störst skillnad.',
  })
  const insights = (await api('GET', `/api/scenarios/${id}`)).insights
  await api('POST', `/api/scenarios/${id}/action-items`, {
    text: 'Ta fram en rutin för att bemöta rykten om broar och vägar inom en timme',
    owner_role: 'Kommunens kommunikationschef',
    priority: 'hög',
    insight_id: insights[0].id,
  })
  await gm.goto(`${BASE}/#/scenarios/${id}/report`)
  const outcome = gm.getByRole('heading', { name: 'Utfall per aktör' })
  await outcome.waitFor()
  await save('aar.png', gm, await around(outcome.locator('xpath=ancestor::section[1]'), 16))

  const slides = await newPage(browser, { width: 1600, height: 900 }, GM, 'presentation')
  await slides.goto(`${BASE}/#/scenarios/${id}/presentation/data,players`)
  const next = slides.getByRole('button', { name: 'Nästa' })
  await next.waitFor()
  const wanted = { Indikatorer: 'presentation-indikatorer.png', Vändpunkter: 'presentation-vandpunkter.png' }
  for (let i = 0; i < 40 && Object.keys(wanted).length; i++) {
    const title = (await slides.locator('h2').first().innerText()).trim()
    const match = Object.keys(wanted).find((word) => title.toLowerCase().startsWith(word.toLowerCase()))
    if (match) {
      await save(wanted[match], slides)
      delete wanted[match]
    }
    if (!(await next.isEnabled())) break
    await next.click()
  }
  if (Object.keys(wanted).length) throw new Error(`Bilderna saknas i presentationen: ${Object.keys(wanted)}`)
  await slides.context().close()
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true })
  const server = await startServer()
  const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL ?? 'msedge' })
  try {
    await homeShots(browser)
    await ownTemplateShot(browser)
    await setupShots(browser)
    await importShot(browser)
    await customMapShot(browser)
    const run = await api('POST', '/api/templates/vastero/start', { mode: 'full' })
    const id = run.id
    await api('PATCH', `/api/scenarios/${id}/ai`, { model: 'none' })
    const invites = await api('GET', `/api/scenarios/${id}/invites`)
    await playTurnOne(id, invites)
    const { gm } = await playTurnTwo(browser, id, invites)
    await finishShots(browser, id, invites, gm)
    await gm.context().close()
    compress()
  } finally {
    await browser.close()
    server.kill()
  }
  if (problems.length) {
    console.log('Fel i konsolen:\n' + problems.join('\n'))
    process.exitCode = 1
  }
}

await main()
