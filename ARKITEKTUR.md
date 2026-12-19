# Arkitektur

En sida om hur Krigsspelsledaren hänger ihop. Läs den innan du ändrar något.

## Kärnbegrepp

- **Scenario:** krisen och analysfrågan. Allt annat hör till ett scenario.
- **Aktör:** en part i spelet, med mål, dolt mål och egna förmågekort.
- **Drag:** en omgång där alla lägger handlingar samtidigt. `current_turn` är det aktuella.
- **Handling:** det en aktör gör i ett drag, med argument för och emot.
- **Avgörande:** 2T6 + modifierare, 7 eller mer lyckas. Spelledaren kan avgöra utan tärning.
- **Faktum:** något som är sant i spelet just nu. Ger inga automatiska plus.
- **Indikator:** en mätare från 0 till 10 som visar vart läget är på väg.
- **Kort:** händelsekort dras ur en gemensam lek, förmågekort tillhör en aktör.
- **Markör:** en pjäs på kartan. En obekräftad markör syns bara för ägaren och spelledaren.
- **Roll:** spelledare, spelare eller publik. Koden i headern `X-Access-Code` avgör.
- **Ingrepp:** när spelledaren går förbi en regel eller ändrar ett utfall, med motivering.

## Regler som aldrig får brytas

1. **Bara `game_logic.py` räknar modifierare och utfall.** `modifier.js` speglar den för
   förhandsvisningen. Ändra båda.
2. **Varje skrivning i ett scenario anropar `mark_changed`.** Annars uppdateras inte de andra
   skärmarna. Undantag: att skapa ett scenario, och AI-förslagen som inte sparas.
3. **Varje svar filtreras efter roll på servern**, aldrig bara i frontend.
4. **Varje spelregel som säger nej har en väg för spelledaren:** `force` + motivering, loggat i
   `gm_interventions`. Regeln kastar `BrokenRule` och prövas med `RuleCheck`. Det som är omöjligt,
   som att dra ur en tom lek, svarar 400 och går inte att gå förbi.
5. **Allt nytt i databasen går via migreringen i `db.py`**, så att gamla databaser fungerar.

## Backend

Beroendena går åt ett håll: `routers` → `rules` → `queries` → `models`.

| Fil | Innehåll |
|---|---|
| `main.py` | appen, CORS och start |
| `models.py` | Pydantic-modeller och gränsvärden |
| `queries.py` | hämtar, bygger svar och filtrerar efter roll |
| `rules.py` | regler som kan säga nej, och loggen över ingrepp |
| `game_logic.py`, `zones.py` | spelets räkneregler och kartans zoner, utan databas |
| `roles.py`, `settings.py` | roller, koder och `.env` |
| `db.py` | tabeller, migrering, exempelscenariot, nollställning och `mark_changed` |
| `ai_advisor.py` | anropen till Claude |

En ny router läggs till i `ROUTERS` i `routers/__init__.py`. Testerna läser samma lista.

## Var varje del finns

Komponenterna ligger i `frontend/src/components/`, sidorna i `frontend/src/pages/`.

| Del | Router | Frontend |
|---|---|---|
| Scenario, drag, rapport | `scenarios.py` | `ScenarioView`, `Report`, `TurnStepper`, `TurnStatus` |
| Aktörer | `actors.py` | `ActorColumn`, `ActorForm` |
| Handlingar, avgörande | `actions.py` | `ActionCard`, `AdjudicateForm`, `Outcome`, `OwnAction` |
| Karta | `map.py` | `Map`, `Token`, `MoveToken` |
| Kort | `cards.py` | `EventDeck`, `CapabilityHand`, `CapabilityPicker` |
| Fakta, indikatorer, insikter | `situation.py` | `SituationFacts`, `IndicatorMeters`, `InsightButton` |
| Roller, inbjudningar, avslöja | `gm.py` | `GmCodeDialog`, `InvitePlayers`, `RevealActions` |
| Ingrepp | `rules.py`, `actions.py`, `cards.py` | `OverrideDialog`, `GmDecision`, `InterventionReport` |
| AI-rådgivaren | `ai.py` | `AiAdvice`, `Narrative` |

Alla anrop till backend går genom `frontend/src/api.js`. Projektorn och spelarvyn frågar efter
ändringar var tredje sekund med `usePolledScenario.js`.
