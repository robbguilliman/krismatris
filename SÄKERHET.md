# Säkerhet

Vad appen sparar, vad som lämnar datorn och hur ni håller nere riskerna. Skrivet för spelledaren och för den som
sköter datorn.

**Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Använd påhittade, öppna scenarier. Skriv inga
personnamn, riktiga planer eller sårbarheter i spelet.

**I rum där sändande utrustning inte får finnas fungerar appen inte.** Den bygger på wifi och på att spelarna har sina
mobiler eller datorer, och de är sändande. Spela då med papper, kort och tärningar. [Spelarbladet](SPELARBLAD.md) och
[spelreglerna](SPELREGLER.md) fungerar även utan appen.

## Kort

| Fråga | Svar |
|---|---|
| Var sparas spelet? | I en fil på spelledarens dator, eller i Docker-volymen `/data` på en egen server. Ingen molntjänst, inga konton |
| Lämnar något datorn? | Bara om ni har lagt in en API-nyckel och klickar på en AI-knapp |
| Vem når appen? | Med `starta` bara er egen dator. Med `starta-med-spelare` alla i samma nätverk. På en egen server bara servern själv, tills en HTTPS-proxy står framför den, se [DRIFT.md](DRIFT.md) |
| Är trafiken krypterad? | Nej, inte med startfilerna. Använd ett nätverk ni litar på. På en egen server bakom en HTTPS-proxy, ja |
| Samlar appen in statistik? | Nej |

## Vad som sparas på datorn

| Fil | Innehåll |
|---|---|
| `backend/wargame.db`, eller `$KRISMATRIS_DATA_DIR/wargame.db` | Allt i spelen: handlingar, samordning, ritningar, dolda mål, anteckningar, spelarnas svar, koderna till spelarlänkar, läslänkar och sekreterarlänkar, egna kartbilder och vad AI:n har kostat |
| `backend/.env`, eller `$KRISMATRIS_DATA_DIR/.env` | Spelledarkoden och API-nyckeln, i klartext |
| Säkerhetskopior av omgångar, `*-omgang.json` | Hela den spelade omgången med dolda mål, anteckningar och en egen kartbild om det finns en. Aldrig koder eller AI-kostnader. Ge inte filen till spelarna |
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

Aldrig: koderna, egna kartbilder, ritningar, era anteckningar, motiveringarna till era ingrepp eller spelarnas svar efter
spelet. Dolda mål i ett pågående spel skickas inte heller. Skriver någon ett personnamn i en handling följer det med. För det som skickas gäller
[Anthropics villkor](https://www.anthropic.com/legal/commercial-terms).

## Stänga av eller låsa AI:n

**Spelledaren:** klicka på **AI-inställningar** längst upp på startsidan och kryssa ur **Tillåt AI i appen**.

**IT-avdelningen:** skriv `KRISMATRIS_AI=av` i `backend/.env`, eller sätt samma namn som miljövariabel i Windows. Då
försvinner AI-knapparna, servern nekar alla AI-anrop och det går inte att slå på AI:n i appen. Den som får ändra filen kan
häva låset där, så sätt miljövariabeln för hela datorn om låset ska hålla. Starta om appen efter en ändrad
miljövariabel. Vill ni vara helt säkra spärrar ni även `api.anthropic.com` i brandväggen. På en egen server är AI:n
låst från början, se [DRIFT.md](DRIFT.md#4-ai-hjälpen).

## Nätverket och koderna

- **Trafiken är okrypterad (http) med startfilerna.** Den som kan avlyssna nätverket kan se koderna och handlingarna.
  Använd ert eget nät eller en mobils internetdelning, inte ett öppet gästnät. På en egen server ska appen alltid ligga
  bakom HTTPS, se [DRIFT.md](DRIFT.md).
- **Koderna** avgör vem som ser vad. Startfilen skapar en spelledarkod på 16 tecken. Byter ni till en egen bör den ha
  minst 12 tecken, gärna 16 på en server, annars varnar det svarta fönstret.
- **Den som gissar spärras.** Tio olika felaktiga koder från samma enhet inom tio minuter ger tio minuters spärr.
  Försöken syns i det svarta fönstret, men aldrig koderna. Spelledarens egen dator spärras inte.
- **Varje länk och QR-kod är en nyckel.** Visa aldrig någon av dem på projektorn.
  - **Spelarlänken**, `#/spela/<kod>`, låter en spelare se och skriva för sin aktör i en omgång.
  - **Lagets läslänk**, `#/lag/<kod>`, visar samma sak, men servern nekar allt som skriver.
  - **Sekreterarlänken**, `#/sekreterare/<kod>`, visar allt i omgången, även dolda mål och anteckningar, och får skriva
    text, rita på kartan och föra loggen. Den kan inte byta steg, avslöja, avgöra, se andra omgångar eller ändra AI:n.
- **Startsidan, projektorn, ritningarna och kartbilderna är öppna** för alla i nätverket. De visar aldrig dolda mål före
  avslöjandet, anteckningar eller handlingar som inte är avslöjade.
- **Ladda bara upp kartbilder som får visas för alla**, till exempel påhittade eller öppna kartor. Aldrig skyddade kartor,
  ritningar över anläggningar eller personuppgifter. Appen tar bara emot PNG, JPG och WebP upp till 5 MB, aldrig SVG, och
  kontrollerar att filen verkligen är en sådan bild.
- **En kartbild kan hämtas av alla som når appen**, med bildens adress. Därför tas uppgifter om plats, kamera och tid
  bort: ett foto med EXIF eller XMP, som ofta mobil- och drönarfoton, vänds rätt och sparas om utan dem. Färgprofilen och
  upplösningen behålls. Bilder utan sådana uppgifter sparas precis som de är. Samma sak görs när en säkerhetskopia läses
  in. Bilder som laddades upp innan rensningen fanns har inte ändrats. Ladda upp dem igen om de är foton.
- **API-nyckeln** går bara att spara från spelledarens dator och visas aldrig igen.

Koderna skyddar mot misstag och enklare försök, inte mot en angripare med tid och verktyg. Öppna aldrig appen mot
internet med okrypterad http.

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

Samma kontroll körs i GitHub Actions vid varje push. Nya brister i beroendena syns då under **Actions**.

**Ett känt undantag: Pillow 13.0.0 och CVE-2026-137940.** Kontrollen i GitHub hoppar över just den sårbarheten
(`--ignore-vuln CVE-2026-137940`), eftersom den är ofarlig för appen:

- Felet finns bara i Pillows `ImageMath`, som räknar på bilder, och appen använder aldrig `ImageMath`. Ett test,
  `backend/tests/test_pillow_usage.py`, ser till att den inte importeras någonstans i backend.
- Felet kräver dessutom en TIFF-bild med 32-bitars pixlar, och appen tar bara emot PNG, JPG och WebP.

Kör du kontrollen själv visar den sårbarheten. Undantaget tas bort och Pillow uppgraderas när en rättad version finns.

## Rapportera en sårbarhet

Öppna [säkerhetssidan på GitHub](https://github.com/robbguilliman/krismatris/security) och klicka på **Report a
vulnerability**. Rapporten är privat. Skriv den inte som ett vanligt ärende, för de är öppna för alla. Beskriv vad som
händer, hur man gör för att se det och vilken version ni använder.
