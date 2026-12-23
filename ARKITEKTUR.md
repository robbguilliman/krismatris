# Arkitektur

Hur koden i Krigsspelsledaren hänger ihop. Läs den innan du ändrar något. Vad spelet är står i
[README.md](README.md), och reglerna i [SPELREGLER.md](SPELREGLER.md).

## Översikt

| Del | Teknik | Mapp |
|---|---|---|
| Frontend | React, Vite och Tailwind CSS | `frontend/src/`: `pages/` är sidorna, `components/` är delarna, `api.js` gör alla anrop |
| Backend | FastAPI (Python) | `backend/`: `routers/` är adresserna, en fil per område |
| Databas | SQLite, utan ORM | `backend/wargame.db` (eller `$KRISMATRIS_DATA_DIR/wargame.db`), skapas vid start |
| AI | Claude via Anthropics Python-bibliotek | `backend/ai_*.py`, `scenario_ai.py` och `analysis_ai.py` |
| E2E-tester | Playwright | `frontend/e2e/` mot isolerad testserver (`server.py`) |

Under utveckling anropar webbläsaren `/api` på port 5173, och Vite skickar det vidare till backend på port 8000. Alla adresser
finns på <http://localhost:8000/docs> när backend är igång med `uvicorn`. Startfilerna stänger av den sidan.

Hos en spelledare är appen ett enda program: `start.py` startar backend, som också visar den färdigbyggda webbsidan
(`website.py`). Se [Startprogrammet och zip-filen](#startprogrammet-och-zip-filen).

Backend-testerna körs i mappen `backend` med den virtuella miljön aktiverad, och webbläsartesterna (Playwright E2E)
i mappen `frontend`:

```bash
pytest
```

```bash
npm run test:e2e
```

## Kärnbegrepp

- **Mall:** ett orört scenariopaket i `scenario_templates`. Inbyggda mallar läses från
  `backend/scenarios/` vid varje start. Egna skapas i Nytt scenario, med Anpassa som eget scenario eller med import, och
  ändras med Redigera (`PUT /api/templates/{key}`).
- **Omgång:** ett spelat scenario, en egen kopia av mallen i `scenarios` (`template_key` och
  `run_number`). Allt annat hör till ett scenario.
- **Aktör:** en part i spelet (2–6 aktörer per scenario), med mål, dolt mål och egna förmågekort.
- **Drag och tid:** ett varv i spelet där alla lägger handlingar samtidigt (`current_turn`). Scenariot kan ha en fri tidsram (`time_scale`), en valfri tidsetikett per drag (`turn_labels`) och en mjuk beslutstimer (`timer_ends_at`, `timer_paused_left`) som aldrig låser inlämningen.
- **Handling:** det en aktör gör i ett drag, med argument för och emot.
- **Avgörande:** 2T6 + modifierare, 7 eller mer lyckas. I fullt läge (`graded_outcome`) ger slutsumman fem nivåer från
  Bakslag (≤ 4) till Klar framgång (10+), och ömsesidigt samordnade handlingar (`coordination`) kan få **+1** vid
  spelledarens godkännande inom samma −3..+3-tak. Spelledaren kan avgöra utan tärning. Slår gruppen egna
  tärningar låses bedömningen först (`assessment`), och alla ser siffran (`announced`) före slaget.
- **Faktum:** något som är sant i spelet just nu. Ger inga automatiska plus.
- **Indikator:** en mätare från 0 till 10 som visar vart läget är på väg.
- **Kort:** händelsekort dras ur en gemensam lek, förmågekort tillhör en aktör.
- **Markör:** en pjäs på kartan. En obekräftad markör syns bara för ägaren och spelledaren.
- **Kartritning:** en taktisk vektorform (`arrow`, `line`, `circle`, `cross`) i `map_annotations` (högst 15 samtidigt, procentkoordinater 0–100). Syns i båda lägena och på rapportens slutkarta, men hör bara till omgången och rensas vid nollställning.
- **Roll:** fem roller styrda av headern `X-Access-Code` i `roles.py`: `gm` (spelledare, `GM_CODE`), `scribe`
  (sekreterare, `scenarios.scribe_code`, knuten till en omgång), `player` (skrivande spelare, `actors.access_code`),
  `viewer` (lagmedlem i 100 % läsläge, `actors.view_code`, nekas på alla skrivande adresser med `403`) och `public`
  (ingen kod).
- **Scenariopaket och omgångs-backup:** ett **scenariopaket** (`packages.py`) beskriver bara startläget som JSON
  (Västerö är `backend/scenarios/vastero.json`). En **säkerhetskopia av omgång** (`run_backup.py`) arkiverar hela den
  spelade omgången inkl. drag, logg och inbäddad kartbild, men aldrig åtkomstkoder.
- **Kartmall:** en av kartorna ö, kust, stad, gräns, rutnät, tomt rutnät och tomt hexagonnät
  (`map_template`). Mallen ritar
  kartan och bestämmer platserna, scenariot namnger zonerna.
- **Zon:** ett namngivet område på kartan. Platsen (`slot`) och ytan kommer från kartmallen.
- **Läge:** `grund` eller `full` (`scenarios.mode`). Styr vad som visas, aldrig spelreglerna. Mallen har
  ett förval (`default_mode`), och `start_mode` är läget som nollställningen går tillbaka till.
- **Ingrepp:** när spelledaren går förbi en regel, ändrar ett utfall eller improviserar, med
  motivering.
- **Improviserat:** kort, markörer, aktörer och förmågekort som lades till mitt i spelet
  (`improvised_turn`). De hör till omgången, aldrig till mallen.
- **Spelledarhändelse:** en berättad händelse utan handling, sparad i `gm_interventions` med
  `kind` `'händelse'`. Texten syns för alla, motiveringen först i rapporten.

## Regler som aldrig får brytas

1. **Bara `game_logic.py` räknar modifierare och utfall.** `modifier.js` speglar den för
   förhandsvisningen. Ändra båda.
2. **Varje skrivning i ett scenario anropar `mark_changed`.** Annars uppdateras inte de andra
   skärmarna. Undantag: att skapa scenarier och mallar, och frågorna till AI:n,
   som bara sparar mätdata.
3. **En omgång skapas bara med `create_scenario_from_package`**, via `start_run`. "Nytt
   scenario" går samma väg men utan mall, och skapas med alla aktörer på en gång. Sedan är aktörerna
   låsta. Med `force` improviseras en aktör som spelledaren styr (`gm_controlled`). Den har ingen
   åtkomstkod (`NULL`) och finns aldrig bland inbjudningarna. Utkastet finns bara i webbläsaren (`setupDraft.js`) tills spelet startas eller sparas som mall. Det som händer i en omgång ändrar aldrig mallen.
4. **Varje svar filtreras efter roll på servern**, aldrig bara i frontend.
5. **Varje spelregel som säger nej har en väg för spelledaren:** `force` + motivering, loggat i
   `gm_interventions`. Regeln kastar `BrokenRule` och prövas med `RuleCheck`. Det som är omöjligt,
   som att dra ur en tom lek, svarar 400 och går inte att gå förbi. Två undantag: högst tre
   indikatorer, för att vyerna och exporten är byggda för det, och att bara aktuellt drag går att
   återöppna, för att senare drag bygger på utfallet.
6. **Allt nytt i databasen går via migreringen i `db.py`**, så att gamla databaser fungerar.
7. **Mall-export innehåller bara startläget, och varken mall-export eller omgångs-backup innehåller åtkomstkoder.**
   Får ett scenario ny grunddata ska den med i `ScenarioPackage`, importen och exporten,
   och i `package_text.py`, mallarna i `frontend/public/mallar/` och `ImportChecklist`. Får en spelad omgång nya
   tabeller eller kolumner ska de också med i `run_backup.py` med korrekt ID-ommappning vid återställning.
8. **Nollställningen återställer varje markör till `start_x`, `start_y` och `start_confirmed` och tömmer `map_annotations`.**
9. **Det som improviseras får `improvised_turn` och ett ingrepp.** Nollställningen tar bort det
   (`delete_improvised`) och exporten hoppar över det. Får en ny tabell improviserat innehåll ska
   båda ändras.
10. **Lägen frågar listan, aldrig `mode` direkt.** `features.py` och `features.js` säger vilka
   funktioner som är på. Ett test jämför dem.
11. **Varje anrop till AI:n går genom `ask_and_log`** i `routers/ai.py`, så att kostnaden sparas även när
   svaret inte går att använda. `build_question` nekar när AI:n är avstängd eller månadstaket är nått.
   Systemtexten (`build_system`) får inte innehålla något som ändras mellan dragen, annars fungerar
   inte cachen. Modeller och priser finns bara i `ai_cost.py`.
12. **`ai_usage` och `advisor_judgments` är mätdata.** Nollställningen behåller dem. Tas omgången bort
   försvinner bedömningarna men inte kostnaden, så att månadstaket stämmer. `AdvisorStats` på mallens kort
   visar hur ofta spelledaren höll med (`count_agreement`), och hämtas först vid klick eftersom det kräver
   spelledarkoden.
13. **Föreslå med AI fyller bara i det som är tomt.** Det spelledaren har skrivit eller valt ändras aldrig. Det gör bara
   **Gör om med AI**, som frågar först och går att ångra. Inget sparas före granskningen i sista steget. Se
   [AI-hjälpen i Nytt scenario](#ai-hjälpen-i-nytt-scenario).
14. **AI-analysen blandas aldrig med speldatan.** Den bygger på bildleken med speldata och spelledarens
   underlag, allt skickat som data och inte i uppdraget. Svaret sparas i `ai_analyses` och skickas bara med
   AI-statusen, som är för spelledaren. `build_parts` tar bort påståenden vars drag inte finns, och märker
   regler som inte är citerade ur underlaget. Bara delar med status `godkänd` läggs till i leken
   (`ai_slides`), och en ändrad text måste godkännas igen. `scenarios.ai_summary` är äldre förslag som
   bara går att läsa.
15. **Alla bilder kommer från samma lek.** `build_deck` i `deck.py` gör rapporten till en `Deck`, och
   presentationen, PDF:en, PowerPoint och Markdown ritar bara den. Nytt innehåll läggs i `deck.py`, aldrig i
   ett av formaten. Handlingar som inte är avslöjade kommer aldrig med. Varje bild har en källa (`source`)
   med etikett och sidfot. Utseendet per källa finns i `deckSources.jsx` och `STYLES` i `deck_export.py`.
   Källorna är `data`, `players` och `ai`, och `include` i adressen väljer dem. Ordningen följer frågorna i en
   AAR: vad ville vi, vad hände, varför, vad gör vi nu. En källas bilder ändras aldrig av de andra källorna.
16. **Spelarnas svar är deras egna.** Tabellen `reflections` har högst ett svar per aktör. Det går att skriva från
   att omgången är avslutad tills målen avslöjas, sedan svarar servern 409. Före avslöjandet får spelledaren bara
   veta vilka som har svarat (`ReflectionStatus`), och rapporten innehåller inga svar för någon roll
   (`visible_reflections`). Spelledaren kan utesluta ett svar men aldrig ändra det. Svaren kapas aldrig på
   bilderna. AI-analysen läser varken svaren, åtgärderna eller bilden om oddsen (`NOT_FOR_AI`).
17. **En åtgärd bygger på en lärdom som finns.** Servern hämtar lärdomens text och drag (`find_lesson`), och en
   lärdom från AI:n måste vara godkänd. Texten sparas i `action_items.lesson`, så att åtgärden går att förstå även om
   insikten tas bort. Ansvarig är en roll: formuläret varnar för namn, servern nekar bara e-post och
   telefonnummer.

## Lägen

`FEATURES` i `features.py` listar varje funktion och i vilka lägen den är på. Vill ni flytta en funktion
ändrar ni listan där och i `frontend/src/features.js`.

- **Backend:** `require_feature` nekar anrop till en avslagen funktion. Svaren innehåller inte heller
  dess data, för någon roll. Data finns kvar i databasen och kommer fram vid byte till fullt läge.
- **Frontend:** `<Feature name="...">` eller `useFeature` visar delen bara när den är på. Sidorna ger
  omgångens läge med `<ModeContext>`.
- **Undantag från regel 5:** en avslagen funktion går inte att gå förbi med `force`, spelledaren byter
  läge i stället. Båda svarar 409. Bara regler som går att gå förbi har headern `X-Can-Force`, och
  bara då öppnas "Gör ändå".
- **Byte:** `POST /api/scenarios/{id}/full-mode`, bara från grund till full. Loggas som ingreppet `läge`.
- Dolda handlingar och avslöjandet är en fast regel i båda lägena och finns inte i listan.

## Backend

Beroendena går åt ett håll: `routers` → `rules` och `templates` →
`packages` → `queries` → `models`.

| Fil | Innehåll |
|---|---|
| `main.py` | appen, CORS och start |
| `start.py` | startprogrammet bakom `starta.bat`: paket, spelledarkod, port och webbläsare |
| `website.py` | visar `frontend/dist` från samma port som API:et |
| `models.py` | Pydantic-modeller och gränsvärden |
| `queries.py` | hämtar, bygger svar och filtrerar efter roll |
| `rules.py` | regler som kan säga nej, och loggen över ingrepp |
| `packages.py` | scenariopaketen: kontroll, felmeddelanden, import och export |
| `run_backup.py` | säkerhetskopiering och atomisk återställning av en hel spelad omgång (med ID-ommappning och färska koder) |
| `package_map.py` | granskning före import (`PackagePreview`, sparar inget) och byte av karta |
| `templates.py` | läser in inbyggda mallar, sparar egna och startar omgångar |
| `package_text.py` | gör om ett underlag i vanlig text till samma innehåll som JSON, och tillbaka (`write_text`) |
| `scenario_ai.py` | AI-hjälpen i Nytt scenario: frågorna, och hur svaret sätts ihop med utkastet |
| `features.py` | vilka funktioner som är på i varje läge, utan databas |
| `game_logic.py`, `zones.py` | spelets räkneregler och kartmallarna, utan databas |
| `roles.py`, `settings.py` | roller och koder, och läsa och skriva `.env` |
| `security.py` | spärren mot gissade koder (`CodeGuard`) och säkerhetshuvudena på alla svar |
| `ai_settings.py` | är AI:n på i hela appen: brytaren, låset och nyckeln |
| `db.py` | tabeller, migrering, nollställning och `mark_changed` |
| `analysis_ai.py` | AI-analysen efter spelet: frågan, och kontrollen av svaret |
| `ai_advisor.py` | uppdraget till AI-rådgivaren, och anropen till Claude |
| `ai_cost.py` | modellerna, priserna och månadstaket |
| `ai_log.py` | sparar kostnader och bedömningar, och räknar hur ofta spelledaren håller med |
| `scenarios/` | de inbyggda mallarna som JSON, en fil per scenario |
| `tests/` | pytest. `fake_ai.py` svarar i stället för den riktiga AI:n |
| `deck.py` | efterhandsanalysen som bilder (inkl. slutkarta `MapBlock`), utan databas |
| `deck_export.py`, `deck_map.py` | ritar bilderna (inkl. slutkarta + redigerbara ritningar) som PowerPoint och Markdown |

En ny router läggs till i `ROUTERS` i `routers/__init__.py`. Testerna läser samma lista.

## Startprogrammet och zip-filen

`starta.bat` och `starta.command` kör `backend/start.py`. Med `--med-spelare` når hela nätverket appen, annars bara den
egna datorn.

1. **I Windows-zippen** följer en egen inbäddad Python (`python/python.exe`) med alla paket färdiginstallerade i
   `python/Lib/site-packages/`. `starta.bat` kör den direkt och `start.py` hoppar över `.venv` (start på några
   sekunder utan installation eller internet). På Mac eller vid start direkt ur källkoden skapas `backend/.venv` första
   gången i stället. Därför får `start.py` bara importera standardbiblioteket högst upp.
2. **Spelledarkoden** skapas i `.env` om den saknas. Webbläsaren öppnas på `#/start/<kod>`, som sparar koden och tar bort
   den ur adressfältet. Det efter `#` skickas aldrig till någon server och hamnar inte i någon logg.
3. **Porten** är den första lediga från 8000 till 8010.
4. `LOCAL_ONLY` säger till `/api/network` att spelarlänkarna inte fungerar, och då förklarar **Bjud in spelare** vad som
   ska göras.

`website.py` gör inget när `frontend/dist` saknas. Har du byggt den visar även `uvicorn` den på port 8000, men den följer
inte med när du ändrar i koden. Använd port 5173 under utveckling.

**Ge ut en ny version:** committa, och kör `backend/.venv/Scripts/python scripts/bygg_release.py <version>`. Versionerna
räknas upp med en decimal i taget: 1.9, 2.0, 2.1. Skriptet bygger
webbsidan, hämtar det officiella Windows embeddable-paketet från python.org (kontrollerat mot låst SHA-256), installerar
alla låsta Windows-paket direkt in i `python/Lib/site-packages/` utan `.pyc`-filer, och skriver zip-filen och dess
kontrollsumma till `release/`.
Det tar bara med filer som finns i git, så databasen, `.env` och egna anteckningar kan inte följa med. Ladda upp båda
filerna under Releases.

**Skärmbilderna:** `scripts/ta_skarmbilder.mjs` tar alla bilder i `screenshots/` utom `ai-analys.png`. Bygg först
frontend med `npm run build`, kör sedan `node scripts/ta_skarmbilder.mjs`. Skriptet startar en egen server på port 8176
med en tillfällig databas och `.env`, spelar två drag i Västerö genom API:t och webbläsaren (Playwright), och
komprimerar bilderna med Pillow. Anrop till AI:n stoppas, så skriptet kostar inget. En annan mapp som argument sparar
bilderna där i stället.

**Docker och egen server:** `Dockerfile` (tvåstegsbygge `node:22-slim` → `python:3.14-slim`, kör som icke-root `app`
med `HIDE_DOCS=1`) och `docker-compose.yml` lagrar databas och `.env` i volymen `/data` via miljövariabeln
`KRISMATRIS_DATA_DIR`. När appen nås via HTTPS eller egen domän (inte `localhost`) använder `InviteLinks.jsx`
automatiskt `window.location.origin` för alla länkar och QR-koder. Se [DRIFT.md](DRIFT.md).

### Kontrollen på GitHub

`.github/workflows/kontroll.yml` körs vid varje push och pull request. Den får bara läsa koden, behöver inga hemligheter och
anropar aldrig AI:n. Resultatet syns under **Actions** och som ett märke överst i README.

| Jobb | Vad det gör | Om det blir rött |
|---|---|---|
| Tester | `pytest` på Windows med Python 3.14 och 3.15 | Läs vilket test som föll, och kör det lokalt |
| Webbsidan och zip-filen | `npm ci`, lint, bygge och `bygg_release.py` | Kör `npm run lint` och `npm run build` i `frontend` |
| Starta zip-filen utan Python och utan internet | `prova_zip.py` packar upp och kör `starta.bat` utan internet och med systemets Python bortrensad ur `PATH` | Texten från det svarta fönstret står sist i loggen |
| Webbläsartester (E2E) | `npm run test:e2e` med Playwright mot isolerad testserver (`frontend/e2e/server.py`, temporär databas och `.env`) | Kör `npm run test:e2e` i `frontend` och läs spårningen i `test-results/` |
| Kända sårbarheter | `pip-audit` och `npm audit --omit=dev` | Uppdatera paketet som nämns, och kör testerna. Det kan hända utan att koden har ändrats |

Ändras `PYTHONS` i `bygg_release.py` ska versionerna i kontrollfilen också ändras.

QR-koderna ritas på servern av `segno` (`POST /api/qr`). En spelarlänk är en nyckel, så den skickas aldrig till en
extern tjänst.

## Säkerheten

Vad som sparas och skickas står i [SÄKERHET.md](SÄKERHET.md). Så är det byggt:

- **Spärren** sitter i `get_role`. Den räknar olika koder, inte anrop, för en gammal flik frågar var tredje sekund. En kod som
  har fungerat från enheten går förbi spärren, men ingen ny kod gör det, inte ens rätt kod. Anrop från datorn själv räknas
  aldrig (`from_this_computer`). Genom Vite-proxyn ser alla anrop ut så, så spärren gäller bara med startfilerna.
- **Adressen ger aldrig en roll.** Den avgör bara spärren och om API-nyckeln får sparas.
- **AI:n i hela appen** kontrolleras av `require_ai_on` före varje anrop som kostar, och en gång till i `ask_claude`. Svaret är
  409, för 403 öppnar frågan om spelledarkoden. `off_reason` säger varför, och frontend döljer knapparna med `isAiOff`.
- **Nyckeln** går bara åt ett håll. `/api/settings/ai` svarar om den finns, aldrig vad den är.
- **Innehållspolicyn** tillåter bara appens egna filer. Lägg därför aldrig till ett typsnitt, en bild eller ett skript från en
  annan adress, och ingen kod direkt i `index.html`.
- **Testerna** använder en egen `.env` med en påhittad nyckel (`conftest.py`), så de kan aldrig ändra din eller kosta pengar.

## Kartmallar

`MAP_TEMPLATES` i `zones.py` är den enda listan över kartor, platser och ytor. Zonernas ytor kopieras
till tabellen `zones` när en omgång skapas och följer med scenariot till frontend, som inte har egna
ytor. `Map` väljer ritning i `mapDrawings.js`. `MapSheet` ritar det gemensamma: zonnamn, vald zon
och hovring.

`blank` (tomt rutnät) och `hex` (tomt hexagonnät) är `fixed`: platserna A1 till H6 skapas av mallen,
och scenariot anger inga zoner. Hexagonernas ytor går in i varandra. Därför väljer `zone_at` (och
`zoneAt.js`) den zon vars mitt är närmast.

`has_map` avgör om kartan visas: när scenariot har markörer, en egen kartbild (`map_image_id`), eller innan det finns aktörer. En ny
aktör får en markör när kartan visas. Med `with_map: false` startar en omgång utan markörer och utan egen kartbild, för
grupper med en egen karta i rummet. Zonerna finns kvar, och `OwnMap` visar platserna i stället.

Egna kartbilder (`POST /api/map-images` för spelledaren, `GET /api/map-images/{id}` öppen för läsning) kontrolleras via
filhuvud (*magic bytes*: bara PNG, JPG och WebP, max 5 MB, aldrig SVG) och lagras i `map_images` i SQLite. De ritas av
`MapBackdrop.jsx` i sina riktiga proportioner med valfritt rutnät (`blank`), hexagonnät (`hex`) eller fri yta (`none`).
Taktiska ritningar (`POST /api/scenarios/{id}/annotations`, `DELETE /api/annotations/{id}`, `DELETE /api/scenarios/{id}/annotations`)
ritas av `MapAnnotations.jsx` i ett eget lager mellan kartbakgrunden och aktörsmarkörerna, med verktygsraden `MapDrawBar.jsx`.

En ny karta: 1) lägg till den i `MAP_TEMPLATES`, 2) rita en SVG och lägg den i `mapDrawings.js`,
3) beskriv platserna i `underlag.txt` och `ai-instruktion.txt`, 4) lägg ett exempelscenario i
`backend/scenarios/`. `test_maps.py` kontrollerar platserna och exemplen.

## AI-hjälpen i Nytt scenario

Steg 1 till 4 har samma två knappar (`SetupAi` och `AiButtons`), och i steg 4 har varje del dem också:

- **Föreslå med AI** fyller bara i det som är tomt.
- **Gör om med AI** ersätter det som finns. Den tar emot ett önskemål och frågar innan något ersätts.

| Steg | Adress | Fyller i | Läggs in av |
|---|---|---|---|
| 1 Scenario | `/api/ai/sketch`, part `scenario` | Titel, bakgrund, analysfråga och tidsram | `merge_sketch`, `takeScenario` |
| 2 Karta | `/api/ai/map` | Kartan om ingen är vald, och vad zonerna heter och stöder | `suggest_zones`, `takeMap` |
| 3 Aktörer | `/api/ai/sketch`, part `actors` | Antal, namn, mål, dolda mål och förmågekort | `merge_actors`, `takeActors` |
| 4 Detaljer | `/api/ai/details`, med `parts` | Händelsekort, indikatorer, startfakta, markörer och AI-underlag, en del eller flera | `build_details`, `takeDetails` |
| 5 Granska och starta | ingen | Bara läsning. Starta spelet eller spara som mall | |

- **Allt ligger i utkastet** (`setupDraft.js`), vare sig det är skrivet för hand eller av AI:n. `toPackage` gör det till ett
  `ScenarioPackage`, och används både när spelet startar (`POST /api/scenarios`) och när det sparas som mall
  (`POST /api/scenarios/import`). Lägg en ny del där, så kommer den med i båda.
- **Kort och markörer pekar på aktörens plats i listan och på platsen på kartan**, aldrig på namn. Därför följer de med när
  en aktör eller zon byter namn. En aktör utan egen markör får en med sitt namn (`placeTokens`).
- **Att göra om** är samma fråga, men med fältet tömt och `redo` med det gamla förslaget och önskemålet. Servern behöver
  därför inga egna regler för det. En karta som spelledaren själv har valt byts aldrig ut (`mapByAi`).
- **Kontrollen görs två gånger.** Servern sätter ihop svaret med utkastet, och sedan jämför webbläsaren med utkastet som det
  ser ut då (`take` i `setupSuggestions.js`). Det som spelledaren ändrade medan AI:n svarade vinner, även när något görs om.
- **Ångra** (`setupHistory.js`) sparar utkastet före varje ändring, högst 30 steg. Allt som skrivs i samma fält är ett steg.
- **Steg 4 visar före klicket** vad som finns och vad som skapas (`DetailsPlan`, `planDetails`). Det som hör till tidigare steg
  skapas inte där, utan listan säger vilket steg det hör till.
- **Inget val är inte samma sak som ingen karta.** `mapChosen` är falskt tills spelledaren eller AI:n har valt. Har
  spelledaren valt att spela utan karta föreslår AI:n ingen.
- **I steg 2 nekas hela förslaget** om en zon inte finns på kartan (503). Anropet har ändå kostat. I steg 1 och 4 rättas för långa
  texter och fel namn i stället, och sedan kontrollerar `ScenarioPackage` allt.
- **Alla ser zonerna.** Därför skickas inga dolda mål med i steg 2, och uppdraget i steg 4 förbjuder texter som antyder dem.
- **Formatet som AI:n svarar i** saknar valfria fält, för API:et tillåter högst 24. Därför är det skilt från `ScenarioPackage`.

**En ny fråga till AI:n** behöver: en sort i `AiKind` och `CALL_SIZES` (och `SETUP_KINDS` om den hör till Nytt scenario), rader i
KOSTNADER.md och SÄKERHET.md, `require_ai_on` före och `ask_and_log` runt anropet, och ett svar i `tests/fake_ai.py`. Kontrollera
utkastet innan något kostar. Adressen läggs till i `test_permissions.py` och `test_views.py`, och antalet betalda adresser i
`test_security.py`. Alla anrop går till Claude. Förbered inte för andra leverantörer eller lokala modeller, det är
vilande tills någon behöver det.

## Egna och inbyggda mallar

- **Inbyggda mallar** läses in från `backend/scenarios/` vid varje start, så en ändring i databasen skrivs över.
- **Egna mallar** sparas av `save_template`. Den skriver aldrig över en mall: samma titel ger en ny nyckel med ett nummer.
  En egen mall får inte heta som en inbyggd (`require_own_title`, 409), och det prövas redan i förhandsvisningen.
- **Redigera** (bara egna mallar) öppnar mallen i Nytt scenario med `editing` i utkastet och sparar med
  `PUT /api/templates/{key}` (`update_template`). Samma kontroller som en import, nyckeln behålls och startade omgångar
  ändras inte. Inbyggda mallar ger 400.
- **Paket → utkast → paket ska vara utan förlust.** `fromPackage` sparar zonernas ordning (`zoneOrder`) och markörernas
  platser (`at`, gäller så länge kartan och zonen är desamma), så att en mall som öppnas och sparas utan ändringar blir
  likadan. `test_draft_roundtrip.py` kör alla inbyggda mallar genom `setupDraft.js` i Node och jämför. Nytt fält i
  ScenarioPackage: lägg det i både `fromPackage` och `toPackage`, annars faller testet.
- **Nyckeln (`key`)** binder mallen till sina omgångar och till statistiken om AI-rådgivaren. Den ska vara densamma även om
  titeln ändras.
- **En omgång är en kopia.** Det som händer med mallen efteråt påverkar den inte.
- **Paketet innehåller dolda mål.** Det skickas bara från adresser med `GM_ONLY`. Listan med mallar är öppen för alla och
  innehåller aldrig paketet.
- **Mallkorten** (`TemplateCard`) visar kartan, titeln och analysfrågan. Knapparna ligger i delen som fälls ut, och högst ett
  kort är öppet.
- **Granskningen delas.** `ScenarioReview` och `MaterialReview` används både vid import (`ImportReview`) och i sista steget i
  Nytt scenario (`SetupReview`). Ändringar där syns på båda ställena.

## Var varje del finns

Komponenterna ligger i `frontend/src/components/`, sidorna i `frontend/src/pages/`.

| Del | Router | Frontend |
|---|---|---|
| Scenario, drag, rapport | `scenarios.py` | `ScenarioView`, `StepPath`, `InputModeToggle` (`inputMode.js`), `DecisionTimer`, `TurnTimeEditor`, `ActorList`, `ToolList`, `ToolDialog`, `SituationSummary`, `TurnSummary`, `GmMenu`, `Report`, `TurnStepper` |
| Mallar, omgångar | `templates.py` | `TemplateCard` (*Anpassa som eget scenario* och *Redigera* via `fromPackage` i `setupDraft.js`), `PlayIntro`, `ScenarioCard` |
| Import, export och säkerhetskopia | `packages.py`, `package_map.py`, `run_backup.py` | `ImportScenario`, `ImportReview`, `ScenarioReview` och `MaterialReview` (delas med Nytt scenario), `ImportChecklist`, `AiInstruction`, `ExportScenario`, `BackupRun`, `RestoreBackup` |
| Nytt scenario | `scenarios.py` | `NewScenario`, `SetupActors`, `SetupDetails` (med `DetailRows`), `SetupReview`, `SavedTemplate` |
| AI-hjälp i Nytt scenario | `ai.py` (med `scenario_ai.py`) | `SetupAi`, `AiButtons`, `DetailsPlan` |
| Lägen | `gm.py` | `Feature`, `SwitchMode`, `ModePicker`, `TurnLine` |
| Aktörer | `actors.py` | `ActorColumn`, `ActorForm` |
| Handlingar, avgörande | `actions.py` | `ActionCard`, `ActionOutcome`, `AdjudicateForm`, `CoordinationBadge`, `LockedRoll`, `AnnouncedNumber`, `Outcome`, `GradeScale`, `OwnAction` |
| Karta | `map.py` | `Map`, `MapSheet`, `MapBackdrop`, `MapAnnotations`, `MapDrawBar`, `MapModal`, `CustomMapUpload`, `IslandSvg` och de andra kartorna, `Token`, `MoveToken` |
| Kort | `cards.py`, `packages.py` (nytt händelsekort) | `EventDeck`, `CapabilityHand`, `CapabilityPicker` |
| Fakta, indikatorer, insikter, anteckningar | `situation.py` | `SituationFacts`, `IndicatorMeters`, `InsightButton`, `NoteForm`, `NoteList` |
| Roller, inbjudningar, avslöja | `gm.py` | `GmCodeDialog`, `InviteLinks`, `Player`, `PlayerGame` (`readOnly` för `#/lag`), `Scribe`, `ScribeGame` (`#/sekreterare`), `ScenarioView` (visa handlingarna) |
| Ingrepp | `rules.py`, `actions.py`, `cards.py` | `OverrideDialog`, `GmDecision`, `InterventionReport` |
| Improvisera | `cards.py`, `packages.py`, `map.py`, `actors.py`, `situation.py` (händelser) | `Improvise` och `Improvise*`, `PlacePicker`, `GmEvents` |
| AI | `ai.py` (med `ai_advisor.py`, `ai_cost.py`, `ai_log.py`) | `AiAdvice`, `Narrative`, `AiPanel`, `AiMaterial`, `AiPrice` |
| Spelarnas svar, åtgärder | `debrief.py` | `Closing`, `ReflectionForm`, `ReflectionReport`, `ActionItemList`, `ActionItemButton` |
| AI-analys efter spelet | `ai.py` (med `analysis_ai.py`) | `AnalysisPanel`, `AnalysisPart`, `LessonsPanel` (äldre förslag) |
| Presentation | `deck.py` | `DeckPanel`, `Presentation`, `DeckSlide`, `DeckChart`, `PrintDeck`, `MethodNote` |
| Guider och spelarblad | `guides.py` | `FirstGame`, `GuideContent`, `PrintSheet` (`FORSTA-SPELET.md`, `SPELARBLAD.md`) |

På skärmar smalare än 1024 pixlar visar spelledarvyn och spelarvyn en flik i taget (`TabBar`, `viewTabs.js`). Det som hör till
andra flikar döljs men tas inte bort, så att halvskriven text finns kvar. Samma sak gäller
aktörerna och verktygen (`ToolDialog`) i spelledarvyn.

`turnPhase.js` räknar ut steget i draget för alla tre vyerna. I spelledarvyn lägger `gmStep.js` till det steg spelledaren själv har gått
fram till, och bestämmer vad huvudknappen gör (`mainChoice`). Ett formulär som gäller just nu lägger sin egen knapp på huvudknappens
plats med `MainAction`.

Alla anrop till backend går genom `frontend/src/api.js`. Projektorn och spelarvyn frågar efter
ändringar var tredje sekund med `usePolledScenario.js`. Projektorn har dessutom ett lokalt
helskärmsläge för kartan (`bigMap` i `Projector.jsx`), och när bara API-nyckeln saknas visar
`SetupAi.jsx` en genväg till `AiSettings` i `NewScenario.jsx`.

## Ljuden

| Fil | Gör |
|---|---|
| `sounds.js` | En funktion per ljud (`playDice`, `playReveal` ...). `SOUNDS` kopplar varje ljud till sin fil i `public/sounds/` och till ett syntetiskt reservljud |
| `roomSound.js` | `soundFor(before, after)` jämför två lägen och väljer högst ett ljud. `useRoomSound` spelar det |
| `soundSettings.js` | Av eller på (`ljud`), volym (`ljudvolym`) och vilken vy som spelar (`ljudplats`), i `localStorage` |

- **Rummets ljud spelas bara av `useRoomSound`**, i projektorn eller i spelledarvyn. Komponenterna spelar aldrig själva, så att
  ljudet inte hörs dubbelt. Ett nytt ljud läggs i `SOUNDS` och i `soundFor`.
- Det första läget ger inget ljud, och därför är en omladdning tyst.
- Dolda markörer ger aldrig ljud, inte heller när spelledarvyn spelar.
- Filerna hämtas vid första klicket på sidan och sparas i minnet. Går en fil inte att hämta eller läsa används reservljudet.
- Filernas ursprung och licens står i [LJUD.md](LJUD.md). `test_sounds.py` kontrollerar filer, licens och storlek.
