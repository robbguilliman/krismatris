# Krigsspelsledaren

[![Kontroll](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml/badge.svg?branch=main)](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml)

![Startsidan: En debatt med tärning, och knappar för att spela exemplet, skapa ett nytt scenario eller importera ett](screenshots/startsida.png)

**Öva på en kris innan den händer.** En grupp spelar parterna i en påhittad kris och argumenterar för sina handlingar.
Spelledaren bedömer argumenten, två tärningar avgör, och appen sammanställer vad som hände och varför.

Ingen vinner. Målet är att få svar på en **analysfråga**, till exempel hur en kommun klarar ett strömavbrott när falska
rykten sprids samtidigt.

**[Kom igång](#kom-igång)** · **[Ditt första spel](FORSTA-SPELET.md)** · **[Spelregler](SPELREGLER.md)** ·
**[Guide för spelledaren](SPELGUIDE.md)** · **[Drift med Docker](DRIFT.md)** · **[Säkerhet](SÄKERHET.md)**

| | |
|---|---|
| **Vilka** | En spelledare och 2–6 aktörer. En aktör kan vara en person eller ett lag. Är ni två som leder kan den andra vara sekreterare |
| **Var** | Alla i samma rum, gärna med en projektor |
| **Vad ni behöver** | En Windows-dator, eller en egen server med Docker. Python följer med i zip-filen. Spelarna kan använda mobiler eller datorer, men måste inte |
| **Vad ni får** | En efterhandsanalys som presentation, PDF, PowerPoint och Markdown, och en åtgärdslista som CSV |

## Ett spel, flera skärmar

**Spelledaren** ser allt och leder spelet. Till vänster finns aktörerna och verktygen, i mitten det steg som gäller och
till höger kartan och läget. Knappen längst ned till höger säger alltid vad som kommer härnäst.

![Spelledarens vy: stegen, tidsetiketten och timern överst, aktörer och verktyg till vänster, en avgjord samordnad handling i mitten, karta med ritningar, fakta och indikatorer till höger](screenshots/spelledarvy.png)

<table>
<tr>
<td width="68%"><img src="screenshots/projektor.png" alt="Projektorn: draget, tidsetiketten, timern, stegen, fakta, indikatorer och aktörerna"></td>
<td width="32%"><img src="screenshots/mobil-handling.png" alt="Spelarens mobil: aktören, draget och timern överst, och fälten för handling, önskat resultat och argument"></td>
</tr>
<tr>
<td><b>Projektorn</b> visar läget för hela rummet: draget, fakta, indikatorer och kartan.</td>
<td><b>Spelarens mobil</b> visar aktörens mål, kort och karta, och där lämnar spelaren in sin handling.</td>
</tr>
</table>

Varje aktör får en **spelarlänk**. Fler i samma lag kan följa spelet med **lagets läslänk**, som bara visar. Den som är
sekreterare får en egen **sekreterarlänk** och skriver in text, fakta och ritningar på kartan, medan spelledaren byter
steg, avslöjar handlingarna och slår tärningarna.

**Spela på bordet.** Kartan och tärningarna kan ligga på bordet medan appen håller ordning på handlingar, utfall och
analys. Kryssa i **Vi har en egen karta** när ni startar och slå med egna tärningar. Spelarna lämnar in på mobilen eller
på papper. Utan skärmar alls fungerar [spelarbladet](SPELARBLAD.md) och [spelreglerna](SPELREGLER.md) på papper.

<p align="center"><img src="screenshots/spelarvy.png" width="760" alt="Spelarvyn på dator i fullt läge: händelsekortet och formuläret till vänster, dolt mål, förmågekort och karta till höger"></p>

## Ett drag i fem steg

| Steg | Vad som händer |
|---|---|
| **1. Läget** | Spelledaren läser upp läget och kan dra ett händelsekort |
| **2. Handlingar** | Alla aktörer skriver samtidigt vad de gör och varför det borde lyckas. Sedan visas allt på en gång |
| **3. Motargument** | De andra letar efter svagheter, en handling i taget |
| **4. Avgör** | Starka argument ger +1 och starka motargument −1. Två tärningar plus summan: **7 eller mer lyckas** |
| **5. Klart** | Utfallet är det nya läget, och nästa drag bygger vidare på det |

<table>
<tr>
<td width="50%"><img src="screenshots/steg1-laget.png" alt="Steg 1: tidsetiketten för draget, händelsekortet Förstärkning från fastlandet och kartan"></td>
<td width="50%"><img src="screenshots/steg2-handlingar.png" alt="Steg 2: kommunens inlämnade handling, växeln Egna skärmar och Skriv på denna skärm, och raden 2 av 4 har lämnat in"></td>
</tr>
<tr>
<td><b>1. Läget:</b> tidsetiketten och händelsekortet sätter ramarna.</td>
<td><b>2. Handlingar:</b> alla skriver samtidigt, och spelledaren ser vilka som är klara.</td>
</tr>
<tr>
<td><img src="screenshots/steg3-motargument.png" alt="Steg 3: kommunens samordnade handling med argumentet för och två motargument från spelarna"></td>
<td><img src="screenshots/steg4-avgor.png" alt="Steg 4: antalet starka argument, godkänd samordning och vad som behövs på tärningarna"></td>
</tr>
<tr>
<td><b>3. Motargument:</b> en handling i taget. Vad talar emot?</td>
<td><b>4. Avgör:</b> argumenten och summan syns innan tärningarna slås.</td>
</tr>
<tr>
<td><img src="screenshots/steg5-klart.png" alt="Steg 5: dragets fyra handlingar med sina utfall, och knappen Starta drag 3"></td>
<td></td>
</tr>
<tr>
<td><b>5. Klart:</b> hela draget samlat innan nästa börjar.</td>
<td></td>
</tr>
</table>

Slå i appen eller med vanliga tärningar på bordet. I **grundläge** blir varje slag lyckat eller misslyckat. I
**fullt läge** visar appen ett **graderat utfall** i fem nivåer, från **Bakslag** (4 eller mindre) till **Klar framgång** (10
eller mer). Graderingen ändrar inte vad som lyckas, den hjälper spelledaren att beskriva utfallet. I fullt läge kan två
aktörer också **samordna** sina handlingar, och väljer de varandra ger det +1. Allt om reglerna finns i
[SPELREGLER.md](SPELREGLER.md).

<p align="center"><img src="screenshots/utfall.png" width="660" alt="Slag 6, plus 1 för samordning, blir 7: stämpeln LYCKAD MED FÖRBEHÅLL, skalan med fem nivåer och vad spelledaren gör nu"></p>

Händer något som scenariot inte räknade med lägger spelledaren till det med **Ingrip**. Reglerna går att gå förbi, men
varje ingrepp kräver en motivering, och den syns i analysen.

## Scenarier och kartor

Appen har åtta färdiga scenarier, och ni kan göra egna för 2–6 aktörer.

| Scenario | Handlar om |
|---|---|
| **Stormen över Västerö** | Strömavbrott och falska rykten på en ö. Börja här |
| **Låsta system i Almvik** | Cyberattack och ransomware mot en kommuns IT och äldreomsorg |
| **Brus före beslutet** | Samordnad desinformation och förtroendekris före en folkomröstning |
| **Tystnad i nätet** | Samordnat cyber- och fysiskt sabotage mot elnät och mobilnät i vinterkyla |
| **Systemfelet** | När ska man berätta om ett fel man inte förstår? |
| **Mörkt i Kvarnstad** | Elen räcker inte till alla i staden |
| **Oljan vid Klippevik** | Miljö, hamn och turism när resurserna inte räcker |
| **Spänning vid Norrvallsgränsen** | En gränskris som växer |

**Grundläget** går att förklara på en minut: handlingar, motargument, tärningar, dolda mål och karta. **Fullt läge**
lägger till graderat utfall, samordning, händelsekort, förmågekort, fakta, indikatorer och insikter. Reglerna är
desamma, och ni kan byta till fullt läge mitt i spelet.

Ett eget scenario bygger ni i fem steg i appen, för hand eller med AI-hjälp. Ni kan också utgå från en färdig mall med
**Anpassa som eget scenario**, eller importera ett underlag i vanlig text. En egen mall går att ändra senare med
**Redigera**.

Välj en av sju inbyggda kartor, ladda upp en **egen kartbild** eller spela med en fysisk karta på bordet. Under spelet
kan spelledaren och sekreteraren rita pilar, linjer, områden och kryss på kartan. Ritningarna syns direkt på alla
skärmar och kommer med i analysen.

<table>
<tr>
<td width="50%"><img src="screenshots/projektor-karta.png" alt="Den förstorade kartan på projektorn med ritningar: strömlöst område, kö vid bron, matning och vårdcentralen"></td>
<td width="50%"><img src="screenshots/egen-karta.png" alt="En egen kustkarta förstorad på projektorn, med rutnätet A1–H6 och aktörernas markörer"></td>
</tr>
<tr>
<td><b>Ritningar på kartan</b> syns direkt för hela rummet.</td>
<td><b>En egen kartbild</b> med rutnät, hexagoner eller fri placering.</td>
</tr>
</table>

## Efter spelet: analysen

Efterhandsanalysen är spelets egentliga resultat. Allt är redan sparat, så ingen behöver föra protokoll. Spelarna svarar
på tre frågor, de dolda målen avslöjas och gruppen bedömer tillsammans om de nåddes.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

Lärdomarna blir åtgärder med en ansvarig roll, aldrig ett namn. Analysen går att visa i helskärm och spara som PDF,
PowerPoint och Markdown, och åtgärdslistan som CSV.

<table>
<tr>
<td width="50%"><img src="screenshots/presentation-indikatorer.png" alt="Bild ur presentationen: hur indikatorerna ändrades från start till drag 2"></td>
<td width="50%"><img src="screenshots/presentation-vandpunkter.png" alt="Bild ur presentationen: tabell med spelets vändpunkter"></td>
</tr>
</table>

## AI är valfritt

Hela spelet fungerar utan AI. Den som vill kan låta Claude hjälpa till att skissa scenarier, föreslå vilka argument som
är starka, skriva utkast till berättelser och göra en efterhandsanalys.

- **AI:n avgör aldrig något.** Spelledaren godkänner, ändrar eller stryker varje del.
- **Det kostar per klick**, och priset står bredvid knappen. Se [KOSTNADER.md](KOSTNADER.md).
- **Nyckeln läggs in i appen**, under **AI-inställningar** längst upp på startsidan.
- **AI:n går att stänga av**, eller låsa helt. Se [SÄKERHET.md](SÄKERHET.md#stänga-av-eller-låsa-ain).

<p align="center"><img src="screenshots/ai-analys.png" width="640" alt="AI-analysen som utkast med hänvisningar till drag och knapparna Godkänn, Ändra och Stryk"></p>

*Texten i bilden skrev Sonnet 5.5 om en tidigare version av exempelspelet.*

## Kom igång

### För spelledare

Bara spelledarens dator behöver appen. Python och alla paket följer med i zip-filen, så inget behöver installeras.
Spelarna behöver bara en webbläsare.

1. **Ladda ner** `krigsspelsledaren-<version>.zip` under
   [Releases](https://github.com/robbguilliman/krismatris/releases). Högerklicka på filen och välj **Extrahera alla**
   (till exempel i Dokument). Vill ni kontrollera att filen är äkta,
   [jämför kontrollsumman](SÄKERHET.md#kontrollera-nedladdningen) först.
2. **Dubbelklicka på en startfil:**

   | Fil | När |
   |---|---|
   | `starta.bat` | Ni spelar på en enda dator |
   | `starta-med-spelare.bat` | Spelarna ansluter med mobil eller egen dator |

   Varnar Windows klickar ni på **Mer information** och **Kör ändå**. Appen startar utan internet på några sekunder.
3. Webbläsaren öppnas och ni är inloggade som spelledare. Klicka på **Spela exemplet: Stormen över Västerö**.

Stäng det svarta fönstret när ni är klara. Allt sparas på datorn, i `backend/wargame.db`.

På Mac heter startfilerna `starta.command` och `starta-med-spelare.command`. De är inte provade på en riktig Mac.

Ska spelarna ansluta med mobiler? Läs [Förbered rummet](SPELGUIDE.md#1-förbered-rummet) först. Där står vad ni gör om
skolans eller jobbets nätverk stoppar mobilerna. Ser något konstigt ut, läs
[Om något krånglar](SPELGUIDE.md#8-om-något-krånglar).

### På egen server

Vill ni köra appen på en server i stället för på en dator i rummet finns en [Dockerfile](Dockerfile) och en
[docker-compose.yml](docker-compose.yml). Spelarlänkarna och QR-koderna får då serverns HTTPS-adress. Se
[DRIFT.md](DRIFT.md).

### För utvecklare

Installera Python 3.14 eller 3.15, Node 22 och Git. Kommandona nedan är för Git Bash i Windows.

**1. Hämta koden**

```bash
git clone https://github.com/robbguilliman/krismatris.git
cd krismatris
cp -n backend/.env.example backend/.env
```

Öppna `backend/.env` och skriv en egen spelledarkod (minst 12 tecken) efter `GM_CODE=`.

**2. Starta backend**

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

På Mac och Linux: `source .venv/bin/activate`.

**3. Starta frontend** (i ett nytt terminalfönster i mappen `krismatris`)

```bash
cd frontend
npm install
npm run dev -- --host
```

**4. Öppna** <http://localhost:5173>.

Testerna för backend körs med `pytest` i mappen `backend`, och webbläsartesterna med `npm run test:e2e` i mappen
`frontend`. Zip-filen till spelledare byggs med `scripts/bygg_release.py`, se [ARKITEKTUR.md](ARKITEKTUR.md):

```bash
backend/.venv/Scripts/python scripts/bygg_release.py <version>
```

Skärmbilderna i dokumenten tas om med ett skript, som spelar exemplet på en egen server:

```bash
cd frontend && npm run build && cd ..
node scripts/ta_skarmbilder.mjs
```

## Säkerhet

Spelen sparas på spelledarens dator, utan konton och utan molntjänst. Ur uppladdade kartbilder tas uppgifter om plats och
kamera bort. Använder ni AI:n skickas texterna om spelet till Anthropic, men aldrig kartbilder, ritningar, koder eller
anteckningar.
**Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Läs mer i [SÄKERHET.md](SÄKERHET.md). Där finns
också vad en skola eller organisation bör komma överens om före en övning med riktiga deltagare.

## Dokumenten

| Fil | Svarar på |
|---|---|
| [FORSTA-SPELET.md](FORSTA-SPELET.md) | Hur leder jag mitt första spel, steg för steg? |
| [SPELARBLAD.md](SPELARBLAD.md) | Vad behöver spelarna veta på en A4-sida? |
| [SPELREGLER.md](SPELREGLER.md) | Hur spelar man? |
| [SPELGUIDE.md](SPELGUIDE.md) | Hur leder man spelet med appen? |
| [DRIFT.md](DRIFT.md) | Hur körs appen på en egen server med Docker och HTTPS? |
| [SÄKERHET.md](SÄKERHET.md) | Vad sparas, och vad lämnar datorn? |
| [KOSTNADER.md](KOSTNADER.md) | Vad kostar AI:n? |
| [ARKITEKTUR.md](ARKITEKTUR.md) | Hur är koden byggd? |
| [LJUD.md](LJUD.md) | Varifrån kommer ljuden? |

## Bakgrund

**Status.** Appen är en prototyp som speltestas. Ett matrisspel visar hur argument och beslut samspelar, inte vad som
kommer att hända.

**Metoden.** Matrisspelet skapades av Chris Engle
[1988](https://wargamingmiscellany.blogspot.com/2016/07/28-years-later-my-small-part-in-early.html). Appen bygger på
hans upplägg och är inspirerad av [MaGCK](https://paxsims.wordpress.com/magck/), av Rex Brynen, Tom Fisher och Tom Mouat.

**Ursprunget.** Appen började som ett bidrag till ett endagshackathon på Teknikhögskolan den 18 december 2026, med temat
vibe engineering, tillsammans med Andreas ([physioulus](https://github.com/physioulus)). Den versionen finns kvar under
taggen [hackathon-2026-12-18](https://github.com/robbguilliman/krismatris/tree/hackathon-2026-12-18).

**Arbetssättet.** Appen är utvecklad med AI-kodagenter som programmerare. robbguilliman har stått för idén,
speldesignen, kraven i varje steg och granskningen av resultatet med tester och säkerhetskontroller.
Appen är utvecklad med Claude Code och Antigravity. Commit-meddelanden märkta [agy] kommer från Antigravity.
Koden och dokumenten är skrivna med AI, men inga bilder eller ljud är AI-genererade: kartorna ritas av koden, ljuden
kommer från Kenney ([LJUD.md](LJUD.md)) och skärmbilderna är tagna ur appen. Inne i appen är AI:n valfri, se
[AI är valfritt](#ai-är-valfritt).

Byggd med React, FastAPI och SQLite. Licens: [MIT](LICENSE).
