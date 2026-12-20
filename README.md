# Krigsspelsledaren

**En debatt med tärning.** En grupp spelar parterna i en påhittad kris. Alla argumenterar för sina
handlingar, spelledaren bedömer argumenten och två tärningar avgör. Appen håller ordning på spelet och
gör en efterhandsanalys av det som hände.

![Startsidan med knappar för att spela exemplet, göra ett nytt scenario eller importera ett, och mallarna](screenshots/startsida.png)

Det är inte ett spel man vinner. Målet är att svara på en **analysfråga**, till exempel hur en kommun
klarar ett strömavbrott när falska rykten sprids samtidigt.

**[Spelregler](SPELREGLER.md)** · **[Guide för spelledaren](SPELGUIDE.md)** · **[Kom igång](#kom-igång)**

## Ett drag i bilder

Bilderna kommer från ett och samma påhittade spel, "Stormen över Västerö".

### 1. Alla lägger sina handlingar i hemlighet

Varje aktör skriver vad den gör och varför det borde lyckas, på en egen mobil eller dator. Projektorn visar
bara vilka som är klara.

<table>
<tr>
<td width="36%"><img src="screenshots/mobil-handling.png" alt="Spelarens mobil: formulär med handling, önskat resultat och argument för"></td>
<td width="64%"><img src="screenshots/projektor-vantar.png" alt="Projektorn: väntar på handlingar, 3 av 4. Tre aktörer är redo och Kraftbolaget väntar"></td>
</tr>
<tr>
<td align="center">Kraftbolagets mobil</td>
<td align="center">Det gemensamma på projektorn</td>
</tr>
</table>

### 2. De andra säger emot

Spelledaren visar alla handlingar samtidigt. Sedan letar de andra efter svagheter. Det är här riskerna kommer fram.

<p align="center"><img src="screenshots/mobil-motargument.png" width="360" alt="Spelarens mobil: motspelarens handling och ett fält för motargument"></p>

### 3. Spelledaren bedömer och tärningarna slås

Starka argument ger +1 och starka motargument −1. **7 eller mer lyckas.** Uträkningen syns före slaget, och
efteråt skriver spelledaren vad som hände.

<table>
<tr>
<td width="46%"><img src="screenshots/avgorande.png" alt="Avgörandet: antal starka argument, förmågekort och uträkningen som visar vad tärningarna måste ge"></td>
<td width="54%"><img src="screenshots/utfall.png" alt="Utfallet: slag 8 minus 1 för argument plus 1 för förmågekort blir 8, med stämpeln LYCKAD och en berättelse"></td>
</tr>
<tr>
<td align="center">Före slaget</td>
<td align="center">Efter slaget</td>
</tr>
</table>

### 4. Kartan visar var alla är

Platsen är ett argument: ett reparationslag som redan står i Hamnen är mer övertygande än ett som är på väg. Klicka på en
markör, så visar radarn vad som är nära.

<p align="center"><img src="screenshots/karta.png" width="720" alt="Kartan över Västerö med markörer i aktörernas färger och en radarring runt Reparationslag 2"></p>

### 5. Utfallet blir det nya läget

Nästa drag bygger på det som hände. Projektorn visar läget för alla i rummet.

![Projektorn i drag 2: stegen i draget, läget, indikatorerna, ett händelsekort, kartan och aktörernas handlingar med utfall](screenshots/projektor.png)

## Efter spelet

Det här är spelets egentliga resultat. Allt har sparats under spelets gång, så ingen behöver föra protokoll. De dolda
målen avslöjas, och gruppen bedömer om de nåddes.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

Analysen går att visa i helskärm och spara som **PDF, PowerPoint eller Markdown**.

<table>
<tr>
<td><img src="screenshots/presentation-indikatorer.png" alt="Bild ur presentationen: diagram över hur indikatorerna ändrades under spelet"></td>
<td><img src="screenshots/presentation-vandpunkter.png" alt="Bild ur presentationen: tabell med spelets vändpunkter"></td>
</tr>
<tr>
<td><img src="screenshots/presentation-ingrepp.png" alt="Bild ur presentationen: spelledarens ingrepp med motiveringar"></td>
<td><img src="screenshots/presentation-ai.png" alt="Bild ur presentationen med egen färg och etiketten AI-analys: lärdomar med hänvisning till drag"></td>
</tr>
</table>

## Börja enkelt, lägg till mer

| Grundläge | Fullt läge |
|---|---|
| Handlingar, motargument, tärning, dolda mål och karta | Dessutom händelsekort, förmågekort, fakta, indikatorer och insikter |
| Går att förklara på en minut | För grupper som har spelat förut |

Reglerna är desamma, och ni kan byta till fullt läge mitt i spelet. Spelledaren leds genom draget i fem steg, med en
huvudknapp som alltid ligger på samma plats. Så här mycket visar grundläget för spelledaren:

![Spelledarvyn i grundläge: stegen överst, aktörerna till vänster, handlingen i mitten och kartan till höger](screenshots/grundlage.png)

Fullt läge, samma scenario:

![Spelledarvyn i fullt läge: samma upplägg, och dessutom förmågekort, fakta och indikatorer](screenshots/spelledarvy.png)

## Egna scenarier

Det finns sex färdiga scenarier. Egna gör ni i fyra steg i appen, eller importerar från en vanlig textfil. Välj
mellan sju kartor, eller använd en egen i rummet.

![Nytt scenario, steg 2: sju kartor att välja mellan, eller ingen karta](screenshots/nytt-scenario.png)

## Spelledaren har sista ordet

Händer något som scenariot inte räknade med lägger spelledaren till det med **Ingrip**. Regler går att gå förbi,
men varje ingrepp kräver en motivering som syns i efterhandsanalysen.

<p align="center"><img src="screenshots/ingrip.png" width="720" alt="Ingrip: en ny spelledarhändelse med text och motivering"></p>

## AI är valfritt

Hela spelet fungerar utan AI. Den som vill kan låta Claude föreslå vilka argument som är starka, skriva utkast och
göra en analys efteråt. **AI:n avgör aldrig något**, och inget ur analysen visas i presentationen förrän spelledaren
har godkänt det.

<p align="center"><img src="screenshots/ai-analys.png" width="760" alt="AI-analysen av Västerö kommun är ett utkast med hänvisningar till drag, och knapparna Godkänn, Ändra och Stryk"></p>

*Texten i bilden skrev Sonnet 5.5 om en tidigare version av samma exempelspel.*

Det kostar bara när spelledaren klickar på en AI-knapp, och priset står bredvid. Se [KOSTNADER.md](KOSTNADER.md).

## Bakgrund

**Metoden.** Matrisspelet skapades av Chris Engle [1988](https://wargamingmiscellany.blogspot.com/2016/07/28-years-later-my-small-part-in-early.html).
Appen bygger på hans upplägg och är inspirerad av [MaGCK](https://paxsims.wordpress.com/magck/), av Rex Brynen,
Tom Fisher och Tom Mouat.

**Ursprunget.** Appen började som ett bidrag till ett endagshackathon på Teknikhögskolan den 18 december 2026, med temat
vibe engineering, tillsammans med Andreas ([physioulus](https://github.com/physioulus)). Den versionen finns kvar under taggen
[hackathon-2026-12-18](https://github.com/robbguilliman/krismatris/tree/hackathon-2026-12-18).

**Arbetssättet.** Appen är utvecklad med Claude Code som programmerare. robbguilliman har stått för idén, speldesignen, kraven
i varje steg och granskningen av resultatet med tester och säkerhetskontroller.

## Status

Appen är en prototyp. Den har ännu inte provspelats i en hel omgång med en full grupp. Ett matrisspel visar hur
argument och beslut samspelar, inte vad som kommer att hända.

## Kom igång

Bara spelledarens dator behöver det här. Spelarna behöver en webbläsare. Installera Python, Node.js och Git
först. Appen är utvecklad med Python 3.14 och Node 22. Kommandona är för Git Bash i Windows.

**1. Hämta koden och skapa inställningsfilen**

```bash
git clone https://github.com/robbguilliman/krismatris.git
cd krismatris
cp -n backend/.env.example backend/.env
```

Öppna `backend/.env` i en textredigerare och skriv en egen kod efter `GM_CODE=`. Den är spelledarens lösenord.

**2. Starta backend**

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

På Mac och Linux: `source .venv/bin/activate`.

**3. Starta frontend, i ett nytt terminalfönster i mappen `krismatris`**

```bash
cd frontend
npm install
npm run dev -- --host
```

**4. Spela.** Öppna <http://localhost:5173> och klicka på **Spela exemplet: Stormen över Västerö**.

Hur ni ansluter mobiler och projektor, och vad ni gör om något krånglar, står i
[guiden](SPELGUIDE.md#1-förbered-rummet).

## Dokumenten

| Fil | Svarar på |
|---|---|
| [SPELREGLER.md](SPELREGLER.md) | Hur spelar man? |
| [SPELGUIDE.md](SPELGUIDE.md) | Hur leder man spelet med appen? |
| [KOSTNADER.md](KOSTNADER.md) | Vad kostar AI:n? |
| [ARKITEKTUR.md](ARKITEKTUR.md) | Hur är koden byggd? |
| [LICENSE](LICENSE) | Hur får koden användas? |

Byggd med React, FastAPI och SQLite. Spelen sparas bara på spelledarens dator. Använder ni AI:n skickas
texterna om spelet till Anthropic.

Licens: [MIT](LICENSE).
