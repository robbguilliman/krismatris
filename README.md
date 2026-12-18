# Krigsspelsledaren

En webbapp för att leda ett **analytiskt matrisspel** (seminariekrigsspel). En grupp spelar
olika parter i en kris, argumenterar för sina handlingar och får svar på en analysfråga.
Appen håller ordning på dragen och sammanställer en efterhandsanalys.

Byggd under en endags-hackathon.

![Startsidan: kort om spelet, stegen i ett drag och pågående scenarier](screenshots/startsida.png)

## Så fungerar det

Ett drag har sex steg. En stegrad i spelet visar var gruppen är och vad som ska göras nu.

1. **Läget och kort:** läs läget. Spelledaren kan dra ett händelsekort som ändrar det.
2. **Handlingar:** alla aktörer lägger sina handlingar innan något avgörs.
3. **Motargument:** övriga aktörer säger vad som talar emot.
4. **Avgörande:** spelledaren bedömer argumenten och två tärningar slås. **7 eller mer lyckas.**
5. **Berättelse och karta:** spelledaren skriver vad som hände och flyttar markörerna som
   påverkades.
6. **Nästa drag:** utfallet blir det nya läget.

![Spelvyn: stegraden överst, karta med radar till vänster och aktörernas handlingar till höger](screenshots/spelvy.png)

### Avgörandet

Starka argument för ger +1 och starka motargument −1. Händelsekort och **förmågekort** kan också
ändra summan, som stannar mellan −3 och +3. Uträkningen visas innan ni slår.

Varje aktör har egna förmågekort för det den är särskilt bra på. Kort med blixt förbrukas, kort
med sköld går att använda flera gånger. Spelledaren bedömer om kortet passar handlingen.

<img src="screenshots/avgorande.png" width="332" alt="Formuläret för avgörande: antal starka argument, valbara förmågekort och uträkningen före slaget">

### Efterhandsanalysen

När spelet är slut visar efterhandsanalysen (AAR) alla drag, utfall, använda kort och
förflyttningar. Där skriver ni också era slutsatser.

![Efterhandsanalysen: utfall per aktör och händelseförlopp med använda förmågekort](screenshots/aar.png)

Läs mer om vad varje funktion gör, och varför, i [SPELGUIDE.md](SPELGUIDE.md).

**Principen: människor bedömer.** Appen räknar, slår tärningar och loggar. Den avgör inte
vad som är ett bra argument. En valfri AI-rådgivare kan föreslå vilka argument som är
starka och skriva utkast till berättelsen, men spelledaren bestämmer.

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
  components/     karta, stegrad, kort, tärningar med mera
  api.js          alla anrop till backend
```

API:ets dokumentation finns på <http://localhost:8000/docs> när backend är igång.

## Begränsningar

- En spelledare kör appen på en delad skärm. Det finns ingen inloggning eller stöd för flera
  enheter samtidigt.
- Kartan och händelsekorten följer med exempelscenariot. Egna scenarier spelas utan dem, men
  kan ha egna förmågekort.
- Ett avgörande går inte att ångra. Det går att nollställa hela scenariot.
- Spelet sparas i `backend/wargame.db`. En äldre databas uppdateras oftast av sig själv när
  backend startas. Vill ni börja om med ett nytt exempelscenario, stoppa backend, döp om filen
  och starta igen.
