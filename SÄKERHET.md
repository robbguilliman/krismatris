# Säkerhet

Vad appen sparar, vad som lämnar datorn och hur ni håller nere riskerna. Skrivet för spelledaren och för den som
sköter datorn.

**Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Använd påhittade, öppna scenarier. Skriv inga
personnamn, riktiga planer eller sårbarheter i spelet.

## Kort

| Fråga | Svar |
|---|---|
| Var sparas spelet? | I en fil på spelledarens dator. Ingen molntjänst, inga konton |
| Lämnar något datorn? | Bara om ni har lagt in en API-nyckel och klickar på en AI-knapp |
| Vem når appen? | Med `starta` bara er egen dator. Med `starta-med-spelare` alla i samma nätverk |
| Är trafiken krypterad? | Nej. Använd ett nätverk ni litar på |
| Samlar appen in statistik? | Nej |

## Vad som sparas på datorn

| Fil | Innehåll |
|---|---|
| `backend/wargame.db` | Allt i spelen: handlingar (inkl. samordning), kartritningar, dolda mål, anteckningar, spelarnas svar och koder, uppladdade egna kartbilder (PNG, JPG eller WebP, max 5 MB) och vad AI:n har kostat |
| `backend/.env` | Spelledarkoden och API-nyckeln, i klartext |
| Webbläsaren | Koden för den som har loggat in, och ljudinställningen |

Filerna är inte krypterade. Slå på diskkryptering, till exempel BitLocker, och lås datorn när ni lämnar den. Tar ni bort en
omgång försvinner den ur appen. Vill ni ta bort allt raderar ni hela mappen, och kopiorna ni har gjort.

## Vad som skickas till Anthropic

Inget, så länge AI:n är av eller saknar nyckel. Annars skickas text när ni klickar på en AI-knapp, aldrig annars:

| Knapp | Vad som skickas |
|---|---|
| Föreslå med AI och Gör om med AI i Nytt scenario, steg 1 och 2 | Det ni har skrivit i steg 1 till 3, utom dolda mål, och ert önskemål |
| Samma knappar i steg 3 och 4 | Det ni har skrivit i Nytt scenario, även dolda mål, och ert önskemål |
| Fråga AI-rådgivaren, Föreslå text med AI | Scenariot, handlingarna och argumenten, händelser, kort, synliga markörer, lägesfakta och ert AI-underlag |
| Skapa AI-analys | Spelets logg med utfall och avslöjade mål, era slutsatser och insikter, och ert AI-underlag |

Aldrig: koderna, egna kartbilder, kartritningar, era anteckningar, motiveringarna till era ingrepp eller spelarnas svar efter spelet. Dolda mål i ett pågående
spel skickas inte heller. Skriver någon ett personnamn i en handling följer det med. För det som skickas gäller
[Anthropics villkor](https://www.anthropic.com/legal/commercial-terms).

## Stänga av eller låsa AI:n

**Spelledaren:** klicka på **AI-inställningar** längst upp på startsidan och kryssa ur **Tillåt AI i appen**.

**IT-avdelningen:** skriv `KRISMATRIS_AI=av` i `backend/.env`, eller sätt samma namn som miljövariabel i Windows. Då
försvinner AI-knapparna, servern nekar alla AI-anrop och det går inte att slå på AI:n i appen. Den som får ändra filen kan
häva låset där, så sätt miljövariabeln för hela datorn om låset ska hålla. Starta om appen efter en ändrad miljövariabel. Vill ni
vara helt säkra spärrar ni även `api.anthropic.com` i brandväggen.

## Nätverket och koderna

- **Trafiken är okrypterad (http).** Den som kan avlyssna nätverket kan se koderna och handlingarna. Använd ert eget nät eller
  en mobils internetdelning, inte ett öppet gästnät.
- **Koderna** avgör vem som ser vad. Startfilen skapar en spelledarkod på 16 tecken. Byter ni till en egen bör den ha minst
  12 tecken, annars varnar det svarta fönstret.
- **Den som gissar spärras.** Tio olika felaktiga koder från samma enhet inom tio minuter ger tio minuters spärr. Försöken syns i
  det svarta fönstret, men aldrig koderna. Spelledarens egen dator spärras inte.
- **En spelarlänk eller QR-kod är en nyckel.** Visa den bara för rätt spelare.
- **Startsidan, projektorn, kartritningar och uppladdade kartbilder är öppna** för alla i nätverket. De visar aldrig dolda mål före avslöjandet, anteckningar eller
  handlingar (och samordningsval) som inte är avslöjade. Ladda bara upp öppna, påhittade eller skissade kartbilder — aldrig skyddade kartor, anläggningsritningar eller personuppgifter. Appen accepterar bara PNG, JPG och WebP (verifierat via filhuvud, max 5 MB, aldrig SVG).
- **API-nyckeln** går bara att spara på spelledarens dator och visas aldrig igen.

Koderna skyddar mot misstag och enklare försök, inte mot en angripare med tid och verktyg. Öppna aldrig appen mot internet.

## Kontrollera nedladdningen

Jämför zip-filens summa med den i `.sha256`-filen bredvid, under
[Releases](https://github.com/robbguilliman/krismatris/releases). Öppna PowerShell i mappen där filen ligger:

```powershell
Get-FileHash .\krigsspelsledaren-*.zip
```

Är summorna lika har filen inte ändrats sedan den laddades upp. Stora och små bokstäver spelar ingen roll.

## Kontrollera beroendena

Alla paket har låsta versioner i `backend/requirements.txt` och `frontend/package-lock.json`. Så här letar du efter kända
sårbarheter. Bara paketens namn och versioner skickas till registren.

```bash
pip install pip-audit
pip-audit -r backend/requirements.txt --no-deps --disable-pip
cd frontend
npm audit
```

Samma kontroll körs på GitHub vid varje push. Den 22 december 2026 fanns inga kända sårbarheter.

## Rapportera en sårbarhet

Öppna [säkerhetssidan på GitHub](https://github.com/robbguilliman/krismatris/security) och klicka på **Report a
vulnerability**. Rapporten är privat. Skriv den inte som ett vanligt ärende, för de är öppna för alla. Beskriv vad som händer, hur
man gör för att se det och vilken version ni använder.
