# Krigsspelsledaren

En webbapp för att leda ett **analytiskt matrisspel** (seminariekrigsspel). En grupp spelar
olika parter i en kris, argumenterar för sina handlingar och får svar på en analysfråga.
Appen håller ordning på dragen och sammanställer en efterhandsanalys.

Byggd under en endags-hackathon.

![Spelvyn: karta med radar till vänster, aktörernas handlingar till höger](screenshots/spelvy.png)

## Så fungerar det

1. Spelledaren kan dra ett **händelsekort** som ändrar läget.
2. Alla aktörer lägger sina **handlingar** innan något avgörs.
3. Övriga aktörer kommer med **motargument**.
4. Spelledaren bedömer argumenten och slår två tärningar. **7 eller mer lyckas.**
5. Utfallet får en berättelse, markörerna flyttas på kartan och nästa drag börjar.

När spelet är slut visar **efterhandsanalysen** (AAR) alla drag, utfall och slutsatser.

![Efterhandsanalysen: utfall per aktör och händelseförlopp](screenshots/aar.png)

Läs mer om vad varje funktion gör, och varför, i [SPELGUIDE.md](SPELGUIDE.md).

**Principen: människor bedömer.** Appen räknar, slår tärningar och loggar. Den avgör inte
vad som är ett bra argument. En valfri AI-rådgivare kan ge förslag, men spelledaren
bestämmer.

## Kom igång

Du behöver Python, Node.js och Git. Appen är utvecklad med Python 3.14 och Node 22.
Kommandona är för Git Bash i Windows. På Mac och Linux skriver du
`source .venv/bin/activate` i stället.

**Hämta koden:**

```bash
git clone https://github.com/robbguilliman/krismatris.git
cd krismatris
```

**Terminal 1, backend:**

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Terminal 2, frontend:**

```bash
cd frontend
npm install
npm run dev -- --host
```

Öppna <http://localhost:5173>. Exempelscenariot "Stormen över Västerö" läggs in första
gången backend startas.

### AI-rådgivaren (valfritt)

Allt utom rådgivaren fungerar utan nyckel. För att använda den behöver du en API-nyckel från
[Claude Console](https://platform.claude.com).

```bash
cp backend/.env.example backend/.env
```

Öppna `backend/.env` och klistra in nyckeln efter `ANTHROPIC_API_KEY=`. Filen ignoreras av
Git. När du frågar rådgivaren skickas texterna om scenariot och handlingen till Anthropic,
så skriv inte in känsliga uppgifter.

## Tester

```bash
cd backend
source .venv/Scripts/activate
pytest
```

## Teknik

| Del | Teknik |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI (Python) |
| Databas | SQLite |
| AI-rådgivare | Claude via Anthropics Python-bibliotek |

```text
backend/
  main.py         API-adresserna
  game_logic.py   spelreglerna, utan databas
  zones.py        kartans zoner
  ai_advisor.py   AI-rådgivaren
  db.py           databasen och exempelscenariot
  tests/          pytest
frontend/src/
  pages/          scenariolista, spelvy och efterhandsanalys
  components/     karta, kort, tärningar med mera
  api.js          alla anrop till backend
```

API:ets dokumentation finns på <http://localhost:8000/docs> när backend är igång.

## Begränsningar

- En spelledare kör appen på en delad skärm. Det finns ingen inloggning eller stöd för flera
  enheter samtidigt.
- Kartan följer med exempelscenariot. Egna scenarier spelas utan karta och händelsekort.
- Om databasens struktur ändras behöver `backend/wargame.db` tas bort och skapas på nytt.
