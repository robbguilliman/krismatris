# Krigsspelsledaren

[![Kontroll](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml/badge.svg?branch=main)](https://github.com/robbguilliman/krismatris/actions/workflows/kontroll.yml)

**En debatt med tärning.** En grupp spelar parterna i en påhittad kris och argumenterar för sina handlingar.
Spelledaren bedömer argumenten, två tärningar avgör, och appen gör en analys av det som hände.

![Spelledarens vy: fem steg överst, aktörerna till vänster, en lyckad handling i mitten, karta, fakta och indikatorer till höger och en huvudknapp längst ned](screenshots/spelledarvy.png)

Ingen vinner. Målet är att få svar på en **analysfråga**, till exempel hur en kommun klarar ett strömavbrott när
falska rykten sprids samtidigt.

**[Spelregler](SPELREGLER.md)** · **[Guide för spelledaren](SPELGUIDE.md)** · **[Kom igång](#kom-igång)**

## Ett spel, tre skärmar

Alla sitter i samma rum. Spelledarens dator kör appen.

<table>
<tr>
<td width="68%"><img src="screenshots/projektor.png" alt="Projektorn: stegen i draget, fakta, indikatorer, händelsekort och aktörernas handlingar med utfall"></td>
<td width="32%"><img src="screenshots/mobil-handling.png" alt="Spelarens mobil: formulär med handling, önskat resultat och argument för"></td>
</tr>
<tr>
<td><b>Projektorn</b> visar det gemensamma läget för alla.</td>
<td><b>Mobilen</b> är spelarens egen. Här skrivs handlingen i hemlighet.</td>
</tr>
</table>

**Spelledarens vy**, bilden högst upp, visar allt och styr spelet. Saknar någon en egen skärm skriver spelledaren in åt den.

## Ett drag i fem steg

Huvudknappen längst ned till höger säger alltid vad som är nästa steg. Bilderna kommer från exemplet
"Stormen över Västerö".

### 1. Läget

Spelledaren läser upp läget och kan dra ett händelsekort, som ändrar förutsättningarna.

![Steg 1: händelsekortet Viralt filmklipp, kartan och knappen Till handlingarna](screenshots/steg1-laget.png)

### 2. Handlingar

Alla skriver samtidigt vad de gör och varför det borde lyckas. Projektorn visar bara vilka som är klara. Sedan
visas alla handlingar på en gång.

<p align="center"><img src="screenshots/projektor-vantar.png" width="640" alt="Projektorn väntar på handlingar, 3 av 4 är klara"></p>

### 3. Motargument

Nu letar de andra efter svagheter, högt i rummet eller på mobilen. Det är här riskerna kommer fram.

![Steg 3: kommunens handling med argument för och motargument, och knappen Börja avgöra](screenshots/steg3-motargument.png)

### 4. Avgör

Starka argument ger +1 och starka motargument −1. **7 eller mer lyckas.** Summan syns innan någon slår. Slå i
appen eller med egna tärningar på bordet.

![Steg 4: antal starka argument, förmågekort och summan bredvid knappen Slå tärningarna](screenshots/steg4-avgor.png)

Efter slaget berättar spelledaren vad som hände.

<p align="center"><img src="screenshots/utfall.png" width="640" alt="Utfallet: slag 8 minus 1 för argument plus 1 för förmågekort blir 8, med stämpeln LYCKAD och en berättelse"></p>

### 5. Klart

Utfallet är det nya läget, och nästa drag bygger på det.

![Steg 5: en sammanfattning av dragets handlingar, lyckade och misslyckade, och knappen Starta drag 2](screenshots/steg5-klart.png)

## Efter spelet: analysen

Det här är spelets egentliga resultat. Allt är redan sparat, så ingen behöver föra protokoll. De dolda målen
avslöjas, och gruppen bedömer om de nåddes.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

Analysen går att visa i helskärm och spara som **PDF, PowerPoint eller Markdown**.

<table>
<tr>
<td><img src="screenshots/presentation-indikatorer.png" alt="Bild ur presentationen: diagram över hur indikatorerna ändrades under spelet"></td>
<td><img src="screenshots/presentation-vandpunkter.png" alt="Bild ur presentationen: tabell med spelets vändpunkter"></td>
</tr>
</table>

## Välj ett scenario eller gör ett eget

Det finns sex färdiga scenarier. Egna gör ni i fyra steg i appen, eller importerar från en vanlig textfil.

![Nytt scenario, steg 2: sju kartor att välja mellan, eller ingen karta](screenshots/nytt-scenario.png)

| Grundläge | Fullt läge |
|---|---|
| Handlingar, motargument, tärning, dolda mål och karta | Dessutom händelsekort, förmågekort, fakta, indikatorer och insikter |
| Går att förklara på en minut | För grupper som har spelat förut |

Bilderna ovan visar fullt läge. Reglerna är desamma, och ni kan byta till fullt läge mitt i spelet.

## Spelledaren har sista ordet

Händer något som scenariot inte räknade med lägger spelledaren till det med **Ingrip**. Regler går att gå förbi,
men varje ingrepp kräver en motivering som syns i analysen.

<p align="center"><img src="screenshots/ingrip.png" width="560" alt="Ingrip: en ny spelledarhändelse med text och motivering"></p>

## AI är valfritt

Hela spelet fungerar utan AI. Den som vill kan låta Claude föreslå vilka argument som är starka, skriva utkast och
göra en analys efteråt. **AI:n avgör aldrig något.** Det kostar bara när spelledaren klickar på en AI-knapp, och
priset står bredvid. Se [KOSTNADER.md](KOSTNADER.md).

<p align="center"><img src="screenshots/ai-analys.png" width="720" alt="AI-analysen är ett utkast med hänvisningar till drag, och knapparna Godkänn, Ändra och Stryk"></p>

*Spelledaren godkänner, ändrar eller stryker varje del. Texten i bilden skrev Sonnet 5.5 om en tidigare version av
exempelspelet.*

## Kom igång

### För spelledare

Bara spelledarens dator behöver appen. Spelarna behöver en webbläsare.

1. **Installera Python** från [python.org](https://www.python.org/downloads/) om datorn saknar det. Kryssa i
   **Add python.exe to PATH**. Med Python 3.14 eller 3.15 på Windows startar appen utan
   internet. Med 3.12 eller 3.13 behöver den internet första gången.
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

På Mac heter filerna `starta.command` och `starta-med-spelare.command`. De är inte provade på en riktig Mac.

![Startsidan med knappar för att spela exemplet, göra ett nytt scenario eller importera ett](screenshots/startsida.png)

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

## Dokumenten

| Fil | Svarar på |
|---|---|
| [SPELREGLER.md](SPELREGLER.md) | Hur spelar man? |
| [SPELGUIDE.md](SPELGUIDE.md) | Hur leder man spelet med appen? |
| [SÄKERHET.md](SÄKERHET.md) | Vad sparas, och vad lämnar datorn? |
| [KOSTNADER.md](KOSTNADER.md) | Vad kostar AI:n? |
| [ARKITEKTUR.md](ARKITEKTUR.md) | Hur är koden byggd? |
| [LJUD.md](LJUD.md) | Varifrån kommer ljuden? |

Byggd med React, FastAPI och SQLite. Spelen sparas bara på spelledarens dator. Använder ni AI:n skickas
texterna om spelet till Anthropic. Appen är inte avsedd för säkerhetsskyddsklassificerade uppgifter.

## Bakgrund

**Status.** Appen är en prototyp. Den har ännu inte provspelats i en hel omgång med en full grupp. Ett matrisspel visar
hur argument och beslut samspelar, inte vad som kommer att hända.

**Metoden.** Matrisspelet skapades av Chris Engle [1988](https://wargamingmiscellany.blogspot.com/2016/07/28-years-later-my-small-part-in-early.html).
Appen bygger på hans upplägg och är inspirerad av [MaGCK](https://paxsims.wordpress.com/magck/), av Rex Brynen,
Tom Fisher och Tom Mouat.

**Ursprunget.** Appen började som ett bidrag till ett endagshackathon på Teknikhögskolan den 18 december 2026, med temat
vibe engineering, tillsammans med Andreas ([physioulus](https://github.com/physioulus)). Den versionen finns kvar under taggen
[hackathon-2026-12-18](https://github.com/robbguilliman/krismatris/tree/hackathon-2026-12-18).

**Arbetssättet.** Appen är utvecklad med Claude Code som programmerare. robbguilliman har stått för idén, speldesignen, kraven
i varje steg och granskningen av resultatet med tester och säkerhetskontroller.

Licens: [MIT](LICENSE).
