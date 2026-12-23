# Säkerhet

Vad appen sparar, vad som lämnar datorn och hur ni håller nere riskerna. Skrivet för spelledaren och för den som
sköter datorn.

**Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Använd påhittade, öppna scenarier. Skriv inga
personnamn, riktiga planer eller sårbarheter i spelet.

**I rum där sändande utrustning inte får finnas fungerar appen inte.** Den bygger på wifi och på att spelarna har sina mobiler
eller datorer, och de är sändande. Spela då ett analogt spel med papper, kort och tärningar. Spelarbladet (SPELARBLAD.md) och
spelreglerna (SPELREGLER.md) fungerar även utan appen.

## Kort

| Fråga | Svar |
|---|---|
| Var sparas spelet? | I en lokal SQLite-fil på spelledarens dator (eller i Docker-volymen `/data` vid serverdrift). Ingen molntjänst, inga konton |
| Lämnar något datorn? | Bara om ni har lagt in en API-nyckel och klickar på en AI-knapp |
| Vem når appen? | Med `starta` bara er egen dator. Med `starta-med-spelare` alla i samma nätverk. På egen server bara servern själv, tills ni ställer en HTTPS-proxy framför den (se [DRIFT.md](DRIFT.md)) |
| Är trafiken krypterad? | Nej vid lokal körning med startfilerna (använd ett nätverk ni litar på). Ja vid serverdrift bakom HTTPS-proxy, se [DRIFT.md](DRIFT.md) |
| Samlar appen in statistik? | Nej |

## Vad som sparas på datorn

| Fil | Innehåll |
|---|---|
| `backend/wargame.db` *(eller `$KRISMATRIS_DATA_DIR/wargame.db`)* | Allt i spelen: handlingar (inkl. samordning), kartritningar, dolda mål, anteckningar, spelarnas svar, åtkomstkoder (spelare, läsvy och sekreterare), uppladdade egna kartbilder (PNG, JPG eller WebP, max 5 MB) och vad AI:n har kostat |
| `backend/.env` *(eller `$KRISMATRIS_DATA_DIR/.env`)* | Spelledarkoden och API-nyckeln, i klartext |
| Säkerhetskopior av omgångar (`*-omgang.json`) | Hela den spelade omgången inkl. dolda mål, anteckningar och ev. inbäddad kartbild – men **aldrig** några åtkomstkoder eller API-kostnadsloggar. Dela inte filen med spelarna |
| Webbläsaren | Koden för den som har loggat in, ljudinställningen och valt inmatningsläge per omgång |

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

- **Trafiken är okrypterad (http) vid lokal körning.** Den som kan avlyssna nätverket kan se koderna och handlingarna. Använd ert eget nät eller
  en mobils internetdelning, inte ett öppet gästnät. Körs appen på en egen server ska den alltid ligga bakom HTTPS (se [DRIFT.md](DRIFT.md)).
- **Koderna** avgör vem som ser vad. Startfilen skapar en spelledarkod på 16 tecken. Byter ni till en egen bör den ha minst
  12 tecken (gärna 16 vid serverdrift), annars varnar det svarta fönstret.
- **Den som gissar spärras.** Tio olika felaktiga koder från samma enhet inom tio minuter ger tio minuters spärr. Försöken syns i
  det svarta fönstret, men aldrig koderna. Spelledarens egen dator spärras inte.
- **Varje länk eller QR-kod är en nyckel:**
  - **Spelarlänken** (`#/spela/<kod>`) ger skriv- och läsrätt för en aktör i en omgång.
  - **Lagets läslänk** (`#/lag/<kod>`) visar samma dolda mål, kort och markörer för aktören men nekar alla ändringar på servern (`403`).
  - **Sekreterarlänken** (`#/sekreterare/<kod>`) ger full insyn i omgångens dolda mål och delade anteckningar samt rätt att redigera text, karta och logg, men kan inte byta steg, avslöja, avgöra, se andra omgångar eller ändra AI-inställningar.
  Visa aldrig någon av dessa QR-koder på projektorn.
- **Startsidan, projektorn, kartritningar och uppladdade kartbilder är öppna** för alla i nätverket. De visar aldrig dolda mål före avslöjandet, anteckningar eller
  handlingar (och samordningsval) som inte är avslöjade. Ladda bara upp öppna, påhittade eller skissade kartbilder — aldrig skyddade kartor, anläggningsritningar eller personuppgifter. Appen accepterar bara PNG, JPG och WebP (verifierat via filhuvud, max 5 MB, aldrig SVG).
- **Uppladdade kartbilder kan hämtas av alla som når appen**, med bildens adress. Därför rensas metadata automatiskt: ett
  foto med EXIF eller XMP (ofta mobil- och drönarfoton) vänds rätt och sparas om utan metadata, så att plats, kamera och
  tidpunkt inte följer med. Färgprofilen och upplösningen behålls. Bilder utan metadata sparas precis som de är. Samma rensning
  görs när en säkerhetskopia återställs. Bilder som redan var uppladdade innan rensningen infördes har inte ändrats: ladda upp dem igen om de är foton.
- **API-nyckeln** går bara att spara på spelledarens dator och visas aldrig igen.

Koderna skyddar mot misstag och enklare försök, inte mot en angripare med tid och verktyg. Öppna aldrig appen direkt med oskyddad HTTP mot internet.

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
npm audit --omit=dev
```

Samma kontroll körs automatiskt i GitHub Actions vid varje push, så eventuella nyupptäckta brister i beroenden syns direkt under **Actions**.

**Ett känt undantag: Pillow 13.0.0 och CVE-2026-137940.** Kontrollen i GitHub hoppar över just den sårbarheten
(`--ignore-vuln CVE-2026-137940`), eftersom den är ofarlig för appen:

- Felet finns bara i Pillows `ImageMath` (heltalsdivision i bildberäkningar), och appen använder aldrig `ImageMath`. Ett test
  (`backend/tests/test_pillow_usage.py`) ser till att den inte importeras någonstans i backend.
- Felet kräver dessutom en TIFF-bild med 32-bitars pixlar, och appen tar bara emot PNG, JPG och WebP.

Kör du kontrollen själv visar den sårbarheten. Undantaget tas bort och Pillow uppgraderas när en rättad version finns.

## Rapportera en sårbarhet

Öppna [säkerhetssidan på GitHub](https://github.com/robbguilliman/krismatris/security) och klicka på **Report a
vulnerability**. Rapporten är privat. Skriv den inte som ett vanligt ärende, för de är öppna för alla. Beskriv vad som händer, hur
man gör för att se det och vilken version ni använder.
