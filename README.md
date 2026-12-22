# Krigsspelsledaren

[![Kontroll](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml/badge.svg?branch=main)](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml)

![Startsidan: En debatt med tärning, och knappar för att spela exemplet, skapa ett nytt scenario eller importera ett](screenshots/startsida.png)

**Öva på en kris innan den händer.** En grupp spelar parterna i en påhittad kris och argumenterar för sina handlingar.
Spelledaren bedömer argumenten, två tärningar avgör, och appen sammanställer vad som hände och varför.

Ingen vinner. Målet är att få svar på en **analysfråga**, till exempel hur en kommun klarar ett strömavbrott när falska
rykten sprids samtidigt.

**[Kom igång](#kom-igång)** · **[Ditt första spel](FORSTA-SPELET.md)** · **[Spelregler](SPELREGLER.md)** · **[Guide för spelledaren](SPELGUIDE.md)** · **[Säkerhet](SÄKERHET.md)**

| | |
|---|---|
| **Vilka** | En spelledare och 2–6 aktörer. En aktör kan vara en person eller en grupp |
| **Var** | Alla i samma rum, gärna med en projektor |
| **Vad ni behöver** | En dator med Python. Spelarna kan använda egna mobiler, men måste inte |
| **Vad ni får** | En färdig efterhandsanalys som presentation, PDF, PowerPoint, Markdown eller CSV |

## Ett spel, tre skärmar

**Spelledaren** ser allt och styr spelet. Aktörerna och verktygen ligger till vänster, kartan (med **Rita** och
**Förstora**) och läget till höger, och knappen längst ned till höger säger alltid vad som är nästa steg. I sidhuvudet
finns även en valfri nedräkningstimer och tidsetikett för draget.

![Spelledarens vy: stegen, tidsetiketten och timern överst, aktörer och verktyg till vänster, en avgjord samordnad handling i mitten, karta med ritningar, fakta och indikatorer till höger](screenshots/spelledarvy.png)

<table>
<tr>
<td width="68%"><img src="screenshots/projektor.png" alt="Projektorn: dragnummer, tidsetikett, nedräkningstimer, stegen i draget, fakta och indikatorer"></td>
<td width="32%"><img src="screenshots/mobil-handling.png" alt="Spelarens mobil: förmågekort, valfri samordning med en annan aktör och knappen Lämna in handlingen"></td>
</tr>
<tr>
<td><b>Projektorn</b> visar det gemensamma läget, eventuell tidsetikett, nedräkning och kartan med ritningar i helskärm.</td>
<td><b>Mobilen</b> är spelarens egen. Här skrivs handlingar, valfri samordning och motargument i hemlighet.</td>
</tr>
</table>

## Ett drag i fem steg

| Steg | Vad som händer |
|---|---|
| **1. Läget** | Spelledaren läser upp läget, kan sätta en tidsetikett för draget och dra ett händelsekort |
| **2. Handlingar** | Alla skriver samtidigt vad de gör och varför det borde lyckas. I fullt läge kan två aktörer prata kort ihop sig i rummet och välja varandra under **Samordning** (högst en partner per drag). En valfri mjuk timer kan räkna ned utan att låsa inlämningen. Sedan visas allt på en gång |
| **3. Motargument** | De andra letar efter svagheter. Här syns direkt vilka aktörer som samordnade ömsesidigt – och var samordningen brast |
| **4. Avgör** | Starka argument ger +1, starka motargument −1 och godkänd ömsesidig samordning +1. Två tärningar plus summan: **7 eller mer lyckas** |
| **5. Klart** | Utfallet är det nya läget, och nästa drag bygger vidare på det |

<table>
<tr>
<td width="50%"><img src="screenshots/steg1-laget.png" alt="Steg 1: tid i krisen, händelsekortet Viralt filmklipp och kartan"></td>
<td width="50%"><img src="screenshots/steg3-motargument.png" alt="Steg 3: kommunens samordnade handling med argument för och motargument"></td>
</tr>
<tr>
<td><b>1. Läget:</b> händelsekort och tidsangivelse sätter ramarna.</td>
<td><b>3. Motargument:</b> en handling i taget – vad talar emot?</td>
</tr>
<tr>
<td><img src="screenshots/steg4-avgor.png" alt="Steg 4: antal starka argument, godkänd samordning +1 och summan bredvid knappen Slå tärningarna"></td>
<td><img src="screenshots/steg5-klart.png" alt="Steg 5: sammanfattning av draget med graderade utfall, kartritningar och knappen Starta drag 2"></td>
</tr>
<tr>
<td><b>4. Avgör:</b> argument, samordning och summa syns tydligt före slaget.</td>
<td><b>5. Klart:</b> sammanfattning av draget innan nästa tar vid.</td>
</tr>
</table>

Slå i appen eller med fysiska tärningar på bordet. I **grundläge** blir varje slag lyckat eller misslyckat. I **fullt
läge** visar appen efter slaget en femgradig utfallsskala – från **Bakslag** (≤ 4) till **Klar framgång** (10+) – som
visar vad som tillförs i sammanfattningen utan att ändra tärningsreglerna:

<p align="center"><img src="screenshots/utfall.png" width="660" alt="Utfall i fullt läge: slag 6 + 1 = 7 ger stämpeln LYCKAD MED FÖRBEHÅLL, med femstegsskalan upplyst och konkret vägledning till spelledaren"></p>

Händer något som scenariot inte räknade med lägger spelledaren till det med **Ingrip** (ny händelse, markör, aktör eller
spelledarhändelse). Regler går att gå förbi, men varje ingrepp kräver en motivering som syns i analysen.

## Scenarier och kartor

Appen innehåller åtta färdiga scenarier, och ni kan skapa egna för 2–6 aktörer.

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

**Grundläget** går att förklara på en minut (handlingar, motargument, tärning, dolda mål och karta). **Fullt läge**
lägger till graderat utfall, samordning, händelsekort, förmågekort, fakta, indikatorer och insikter. Reglerna är
desamma, och ni kan byta från grundläge till fullt läge mitt i spelet.

Egna scenarier bygger ni i fem steg i appen (för hand eller med AI-hjälp) eller importerar från en vanlig textfil. Ni
kan välja mellan sju inbyggda kartor, ladda upp en **egen kartbild** (PNG, JPG eller WebP med valfritt rutnät,
hexagonnät eller fri yta) eller spela med en fysisk karta på bordet. Under spelet kan spelledaren i båda lägena rita
skarpa **taktiska markeringar** direkt på kartan (**Pil**, **Spärrlinje**, **Område** och **Kryss ✕** med kort etikett)
som synkas till projektorn, mobilerna och slutkartan i efterhandsanalysen.

<table>
<tr>
<td width="50%"><img src="screenshots/projektor-karta.png" alt="Förstorad karta på projektorn med taktiska ritningar: strömlöst område, kö vid bron och elledning"></td>
<td width="50%"><img src="screenshots/egen-karta.png" alt="Egen uppladdad kustkarta i förstorad projektorvy med rutnät A1–H6 och aktörsmarkörer"></td>
</tr>
<tr>
<td><b>Taktisk kartritning:</b> pilar, spärrlinjer, områden och kryss synkas direkt till hela rummet.</td>
<td><b>Egen kartbild:</b> ladda upp en karta och lägg på rutnät, hexagonnät eller fri placering.</td>
</tr>
</table>

## Efter spelet: analysen

Efterhandsanalysen är spelets egentliga resultat. Allt är redan sparat, så ingen behöver föra protokoll. Spelarna svarar
på tre frågor på sina skärmar, de dolda målen avslöjas och gruppen bedömer tillsammans om de nåddes. Slutkartan med
taktiska ritningar, samordnade drag och alla argument finns med.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

Lärdomarna görs till konkreta åtgärder med en ansvarig roll (aldrig personnamn). Hela analysen går att visa i helskärm
och spara som **PDF, PowerPoint, Markdown** och **CSV** (för åtgärdslistan).

<table>
<tr>
<td width="50%"><img src="screenshots/presentation-indikatorer.png" alt="Bild ur presentationen: diagram över hur indikatorerna ändrades under spelet"></td>
<td width="50%"><img src="screenshots/presentation-vandpunkter.png" alt="Bild ur presentationen: tabell med spelets vändpunkter"></td>
</tr>
</table>

## AI är valfritt

Hela spelet fungerar utan AI. Den som vill kan låta Claude hjälpa till att skissa scenarier, föreslå vilka argument som
är starka, skriva utkast till berättelser och göra en efterhandsanalys.

- **AI:n avgör aldrig något.** Spelledaren granskar, godkänner, ändrar eller stryker varje del.
- **Kostar bara per klick**, och ungefärligt pris visas bredvid varje AI-knapp. Se [KOSTNADER.md](KOSTNADER.md).
- **Aktiveras med egen nyckel** från Anthropic under **AI-inställningar** längst upp på startsidan (eller direkt i *Nytt scenario*).
- **Kan stängas av eller låsas** helt i appen eller via miljövariabel. Se [SÄKERHET.md](SÄKERHET.md).

<p align="center"><img src="screenshots/ai-analys.png" width="640" alt="AI-analysen som utkast med hänvisningar till drag och knapparna Godkänn, Ändra och Stryk"></p>

*Texten i bilden skrev Sonnet 5.5 om en tidigare version av exempelspelet.*

## Kom igång

### För spelledare

Bara spelledarens dator behöver appen. Spelarna behöver bara en webbläsare.

1. **Installera Python** från [python.org](https://www.python.org/downloads/) om datorn saknar det, och kryssa i
   **Add python.exe to PATH**. Med Python 3.14 eller 3.15 på Windows startar appen utan internet; med 3.12 eller 3.13
   behövs internet första gången.
2. **Ladda ner** `krigsspelsledaren-<version>.zip` under
   [Releases](https://github.com/robbguilliman/krismatris/releases). Högerklicka på filen och välj **Extrahera alla**.
   Vill ni kontrollera att filen är äkta, [jämför kontrollsumman](SÄKERHET.md#kontrollera-nedladdningen) först.
3. **Dubbelklicka på en startfil:**

   | Fil | När |
   |---|---|
   | `starta.bat` | Ni spelar på en enda dator |
   | `starta-med-spelare.bat` | Spelarna ansluter med mobil eller egen dator |

   Varnar Windows klickar ni på **Mer information** och **Kör ändå**. Första starten tar ett par minuter.
4. Webbläsaren öppnas och ni är inloggade som spelledare. Klicka på **Spela exemplet: Stormen över Västerö**.

Stäng det svarta fönstret när ni är klara. Allt sparas lokalt i `backend/wargame.db`.

| Bra att veta | Gör så här |
|---|---|
| **Skol- eller jobbnätverk** | Blockerar nätverket spelarnas mobiler, dela internet (hotspot) från en mobil och anslut datorn och mobilerna dit |
| **Webbläsartillägg** | Ser sidan trasig ut (t.ex. stora ikoner eller vita knappar längst ned, främst i Firefox), stäng av tillägget för sidan eller öppna i ett privat/inkognito-fönster |
| **AI-nyckel** | Valfritt. Läggs in under **AI-inställningar** på startsidan med en API-nyckel från Anthropic (`console.anthropic.com`) |

På Mac heter startfilerna `starta.command` och `starta-med-spelare.command` (inte provade på en riktig Mac). Är
Releases tom, använd stegen [för utvecklare](#för-utvecklare). Mer om rum, projektor, mobiler och felsökning finns i
[SPELGUIDE.md](SPELGUIDE.md#1-förbered-rummet) och [FORSTA-SPELET.md](FORSTA-SPELET.md).

### För utvecklare

Installera Python 3.14, Node 22 och Git. Kommandona nedan är för Git Bash i Windows.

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

Testerna körs med `pytest` i mappen `backend`. Release-zippen för spelledare byggs med `scripts/bygg_release.py` (se
[ARKITEKTUR.md](ARKITEKTUR.md)):

```bash
backend/.venv/Scripts/python scripts/bygg_release.py 1.5
```

## Säkerhet

Spelen, kartritningar och uppladdade kartbilder sparas lokalt på spelledarens dator, utan konton och molntjänst.
Använder ni AI:n skickas texterna om spelet (aldrig kartbilder, ritningar, koder eller anteckningar) till Anthropic.
**Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Läs mer i [SÄKERHET.md](SÄKERHET.md).

## Dokumenten

| Fil | Svarar på |
|---|---|
| [FORSTA-SPELET.md](FORSTA-SPELET.md) | Hur leder jag mitt första spel, steg för steg? |
| [SPELARBLAD.md](SPELARBLAD.md) | Vad behöver spelarna veta på en A4-sida? |
| [SPELREGLER.md](SPELREGLER.md) | Hur spelar man? |
| [SPELGUIDE.md](SPELGUIDE.md) | Hur leder man spelet med appen? |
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

Byggd med React, FastAPI och SQLite. Licens: [MIT](LICENSE).
