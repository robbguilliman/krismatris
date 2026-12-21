# Krigsspelsledaren

[![Kontroll](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml/badge.svg?branch=main)](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml)

![Startsidan: En debatt med tärning, och knappar för att spela exemplet, göra ett nytt scenario eller importera ett](screenshots/startsida.png)

**Öva på en kris innan den händer.** En grupp spelar parterna i en påhittad kris och argumenterar för sina handlingar.
Spelledaren bedömer argumenten, två tärningar avgör, och appen sammanställer vad som hände och varför.

Ingen vinner. Målet är att få svar på en **analysfråga**, till exempel hur en kommun klarar ett strömavbrott när falska
rykten sprids samtidigt.

**[Kom igång](#kom-igång)** · **[Ditt första spel](FORSTA-SPELET.md)** · **[Spelregler](SPELREGLER.md)** · **[Guide för spelledaren](SPELGUIDE.md)** · **[Säkerhet](SÄKERHET.md)**

| | |
|---|---|
| **Vilka** | En spelledare och 2–4 aktörer. En aktör kan vara en person eller en grupp |
| **Var** | Alla i samma rum, gärna med en projektor |
| **Vad ni behöver** | En dator med Python. Spelarna kan använda sina mobiler, men måste inte |
| **Vad ni får** | En färdig analys som PDF, PowerPoint eller Markdown |

## Ett spel, tre skärmar

**Spelledaren** ser allt och styr spelet. Knappen längst ned till höger säger alltid vad som är nästa steg.

![Spelledarens vy: fem steg överst, aktörerna och verktygen till vänster, en lyckad handling i mitten, karta, fakta och indikatorer till höger](screenshots/spelledarvy.png)

<table>
<tr>
<td width="68%"><img src="screenshots/projektor.png" alt="Projektorn: stegen i draget, fakta, indikatorer, händelsekort och aktörernas handlingar"></td>
<td width="32%"><img src="screenshots/mobil-handling.png" alt="Spelarens mobil: formulär med handling, önskat resultat och argument för"></td>
</tr>
<tr>
<td><b>Projektorn</b> visar det gemensamma läget för alla. Kartan går att förstora över hela skärmen.</td>
<td><b>Mobilen</b> är spelarens egen. Här skrivs handlingen i hemlighet.</td>
</tr>
</table>

## Ett drag i fem steg

| Steg | Vad som händer |
|---|---|
| **1. Läget** | Spelledaren läser upp läget och kan dra ett händelsekort |
| **2. Handlingar** | Alla skriver samtidigt vad de gör och varför det borde lyckas. Sedan visas allt på en gång |
| **3. Motargument** | De andra letar efter svagheter. Det är här riskerna kommer fram |
| **4. Avgör** | Starka argument ger +1 och starka motargument −1. Två tärningar plus summan: **7 eller mer lyckas** |
| **5. Klart** | Utfallet är det nya läget, och nästa drag bygger på det |

<table>
<tr>
<td width="50%"><img src="screenshots/steg1-laget.png" alt="Steg 1: händelsekortet Viralt filmklipp och kartan"></td>
<td width="50%"><img src="screenshots/projektor-vantar.png" alt="Steg 2: projektorn visar att 3 av 4 aktörer har lagt sin handling, men inte vad de har skrivit"></td>
</tr>
<tr>
<td><b>1.</b> Händelsekortet ändrar förutsättningarna.</td>
<td><b>2.</b> Projektorn visar vilka som är klara, inte vad de skrev.</td>
</tr>
<tr>
<td><img src="screenshots/steg3-motargument.png" alt="Steg 3: kommunens handling med argument för och motargument"></td>
<td><img src="screenshots/steg4-avgor.png" alt="Steg 4: antal starka argument, förmågekort och summan bredvid knappen Slå tärningarna"></td>
</tr>
<tr>
<td><b>3.</b> En handling i taget: vad talar emot?</td>
<td><b>4.</b> Summan syns innan någon slår.</td>
</tr>
</table>

Slå i appen eller med egna tärningar på bordet. Efter slaget berättar spelledaren vad som hände:

<p align="center"><img src="screenshots/utfall.png" width="640" alt="Utfallet: slag 8 minus 1 för argument plus 1 för förmågekort blir 8, med stämpeln LYCKAD och en berättelse"></p>

Händer något som scenariot inte räknade med lägger spelledaren till det med **Ingrip**. Regler går att gå förbi, men varje
ingrepp kräver en motivering som syns i analysen.

## Efter spelet: analysen

Det här är spelets egentliga resultat. Allt är redan sparat, så ingen behöver föra protokoll. Spelarna svarar på tre
frågor, de dolda målen avslöjas och gruppen bedömer om de nåddes.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

Lärdomarna blir åtgärder med en ansvarig roll. Hela analysen går att visa i helskärm och spara som **PDF, PowerPoint
eller Markdown**.

<table>
<tr>
<td width="50%"><img src="screenshots/presentation-indikatorer.png" alt="Bild ur presentationen: diagram över hur indikatorerna ändrades under spelet"></td>
<td width="50%"><img src="screenshots/presentation-vandpunkter.png" alt="Bild ur presentationen: tabell med spelets vändpunkter"></td>
</tr>
</table>

## Sex färdiga scenarier, eller ett eget

| Scenario | Handlar om |
|---|---|
| **Stormen över Västerö** | Strömavbrott och falska rykten på en ö. Börja här |
| **Kön vid Tallmo** | Två grannländer och en övergång som slutar fungera |
| **Systemfelet** | När ska man berätta om ett fel man inte förstår? |
| **Mörkt i Kvarnstad** | Elen räcker inte till alla i staden |
| **Oljan vid Klippevik** | Miljö, hamn och turism när resurserna inte räcker |
| **Spänning vid Norrvallsgränsen** | En gränskris som växer |

Egna scenarier gör ni i fem steg i appen, för hand eller med AI-hjälp, eller importerar från en vanlig textfil. Det finns sju kartor, och ni kan
också spela med en egen karta på bordet.

<p align="center"><img src="screenshots/nytt-scenario.png" width="720" alt="Nytt scenario, steg 2: AI-hjälpen överst, sju kartor att välja mellan och zonerna på den valda kartan"></p>

**Grundläget** går att förklara på en minut. **Fullt läge** har dessutom händelsekort, förmågekort, fakta, indikatorer och
insikter, som på bilderna ovan. Reglerna är desamma, och ni kan byta till fullt läge mitt i spelet.

## AI är valfritt

Hela spelet fungerar utan AI. Den som vill kan låta Claude föreslå vilka argument som är starka, skriva utkast och göra
en analys efteråt.

- **AI:n avgör aldrig något.** Spelledaren godkänner, ändrar eller stryker varje del.
- **Det kostar bara när ni klickar** på en AI-knapp, och priset står bredvid. Se [KOSTNADER.md](KOSTNADER.md).
- **Så slår du på AI:n:** klicka på **AI-inställningar** längst upp på startsidan (eller direkt i *Nytt scenario*) och klistra in en egen API-nyckel från Anthropic (`console.anthropic.com`).
- **AI:n går att stänga av** i hela appen.

<p align="center"><img src="screenshots/ai-analys.png" width="640" alt="AI-analysen är ett utkast med hänvisningar till drag, och knapparna Godkänn, Ändra och Stryk"></p>

*Texten i bilden skrev Sonnet 5.5 om en tidigare version av exempelspelet.*

## Kom igång

### För spelledare

Bara spelledarens dator behöver appen. Spelarna behöver en webbläsare.

1. **Installera Python** från [python.org](https://www.python.org/downloads/) om datorn saknar det. Kryssa i
   **Add python.exe to PATH**. Med Python 3.14 eller 3.15 på Windows startar appen utan internet. Med 3.12 eller 3.13
   behöver den internet första gången.
2. **Ladda ner** `krigsspelsledaren-<version>.zip` under
   [Releases](https://github.com/robbguilliman/krismatris/releases). Högerklicka på filen och välj **Extrahera alla**.
   Vill ni kontrollera att filen är äkta, [jämför kontrollsumman](SÄKERHET.md#kontrollera-nedladdningen) först.
3. **Dubbelklicka på en startfil:**

   | Fil | När |
   |---|---|
   | `starta.bat` | Ni spelar på en enda dator |
   | `starta-med-spelare.bat` | Spelarna ansluter med mobil eller egen dator |

   Varnar Windows, klicka på **Mer information** och **Kör ändå**. Första starten tar ett par minuter.
4. Webbläsaren öppnas och ni är inloggade som spelledare. Klicka på **Spela exemplet: Stormen över Västerö**.

Stäng det svarta fönstret när ni är klara. Spelet är sparat.

*Tips:* AI-hjälpen är valfri och kräver en egen API-nyckel från Anthropic (läggs in under **AI-inställningar** på startsidan). Blockerar ett skol- eller jobbnätverk spelarnas mobiler, dela internet (hotspot) från en mobil och anslut alla enheter dit. Ser sidan konstig ut med jättestora ikoner eller vita knappar längst ned beror det oftast på ett webbläsartillägg (särskilt i Firefox) — stäng av tillägget för sidan eller öppna i ett privat/inkognito-fönster.

Är sidan Releases tom finns ingen färdig version än. Starta då med stegen [för utvecklare](#för-utvecklare).

På Mac heter filerna `starta.command` och `starta-med-spelare.command`. De är inte provade på en riktig Mac.

Hur ni ansluter projektor och mobiler står i [guiden](SPELGUIDE.md#1-förbered-rummet). Där står också vad ni gör
[om något krånglar](SPELGUIDE.md#8-om-något-krånglar).

### För utvecklare

Installera Python 3.14, Node 22 och Git. Kommandona är för Git Bash i Windows.

**1. Hämta koden**

```bash
git clone https://github.com/robbguilliman/krismatris.git
cd krismatris
cp -n backend/.env.example backend/.env
```

Öppna `backend/.env` och skriv en egen kod efter `GM_CODE=`. Den är spelledarens lösenord.

**2. Starta backend**

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

På Mac och Linux: `source .venv/bin/activate`.

**3. Starta frontend, i ett nytt terminalfönster i mappen `krismatris`**

```bash
cd frontend
npm install
npm run dev -- --host
```

**4. Öppna** <http://localhost:5173>.

Testerna körs med `pytest` i mappen `backend`. Zip-filen till spelledare byggs så här, se
[ARKITEKTUR.md](ARKITEKTUR.md):

```bash
backend/.venv/Scripts/python scripts/bygg_release.py 1.0
```

## Säkerhet

Spelen sparas bara på spelledarens dator, utan konton och molntjänst. Använder ni AI:n skickas texterna om spelet till
Anthropic. **Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.** Mer står i [SÄKERHET.md](SÄKERHET.md).

## Dokumenten

<!-- agy -->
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

**Status.** Appen är en prototyp som speltestas. Den har ännu inte spelats en hel omgång med en full grupp. Ett matrisspel visar
hur argument och beslut samspelar, inte vad som kommer att hända.

**Metoden.** Matrisspelet skapades av Chris Engle [1988](https://wargamingmiscellany.blogspot.com/2016/07/28-years-later-my-small-part-in-early.html).
Appen bygger på hans upplägg och är inspirerad av [MaGCK](https://paxsims.wordpress.com/magck/), av Rex Brynen,
Tom Fisher och Tom Mouat.

**Ursprunget.** Appen började som ett bidrag till ett endagshackathon på Teknikhögskolan den 18 december 2026, med temat
vibe engineering, tillsammans med Andreas ([physioulus](https://github.com/physioulus)). Den versionen finns kvar under taggen
[hackathon-2026-12-18](https://github.com/robbguilliman/krismatris/tree/hackathon-2026-12-18).

**Arbetssättet.** Appen är utvecklad med Claude Code som programmerare. robbguilliman har stått för idén, speldesignen, kraven
i varje steg och granskningen av resultatet med tester och säkerhetskontroller.

Byggd med React, FastAPI och SQLite. Licens: [MIT](LICENSE).
