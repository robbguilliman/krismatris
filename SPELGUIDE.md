# Guide för spelledaren

Hur ni leder ett spel med appen, i den ordning ni gör det. Reglerna står i [SPELREGLER.md](SPELREGLER.md), och
hur appen installeras står i [README](README.md#kom-igång).

1. [Förbered rummet](#1-förbered-rummet)
2. [Välj scenario](#2-välj-scenario)
3. [Starta](#3-starta)
4. [Led ett drag](#4-led-ett-drag)
5. [Verktygen i fullt läge](#5-verktygen-i-fullt-läge)
6. [När något oväntat händer](#6-när-något-oväntat-händer)
7. [Avsluta och analysera](#7-avsluta-och-analysera)
8. [AI-hjälpen (valfri)](#8-ai-hjälpen-valfri)
9. [Om något krånglar](#9-om-något-krånglar)

**Kort version:** starta appen, visa projektorn, skicka spelarna sina länkar och klicka på **huvudknappen** längst ned till höger. Den
säger alltid vad som är nästa steg.

## 1. Förbered rummet

Bara spelledarens dator kör appen. Den visar två fönster: **spelledarvyn** för er och **projektorvyn** för alla.

| Vem | Kommer in med | Ser |
|---|---|---|
| Spelledare | spelledarkoden | allt |
| Spelare | sin egen länk | det gemensamma läget, sitt dolda mål, sina kort och sina handlingar |
| Publik | ingen kod | startsidan och projektorvyn |

Koderna finns för att ingen ska öppna fel vy av misstag. Trafiken är inte krypterad, så använd ett nätverk ni
litar på.

### Spelledarkoden

Koden står efter `GM_CODE=` i filen `backend/.env`. Appen frågar efter den första gången, sedan minns webbläsaren den.

- **Ändra koden:** skriv en ny i filen och spara. Den gäller direkt. Använd a–z, siffror och bindestreck.
- **Raden är tom:** då skapar backend en ny kod vid varje start. Den står efter `Spelledarkod:` i terminalen.
- **Dela inte filen.** Git ignorerar den, så den följer inte med till GitHub.

### Projektorn

1. Anslut projektorn och **utöka** skrivbordet (Windows + P, "Utöka"). Speglar ni skärmen ser alla spelledarvyn.
2. Klicka **Visa projektorn** i spelet och dra fönstret till projektorn. F11 ger helskärm.

Projektorvyn har inga knappar och följer med av sig själv inom några sekunder.

### Spelarnas mobiler och datorer

1. Anslut alla enheter till samma wifi.
2. Starta frontend **med `--host`**: `npm run dev -- --host`. Annars svarar appen bara på er egen dator.
3. Frågar Windows om Node.js får använda nätverket, välj **Tillåt** för privata nätverk.
4. Klicka **Bjud in spelare** i spelets första steg, eller under **Inställningar**. Klicka **Kopiera länk** vid en aktör och skicka länken till den spelaren.
5. Spelaren öppnar länken och kontrollerar att rätt aktör visas överst.

På mobilen har spelaren fyra flikar längst ned. En prick betyder att något nytt har hänt där.

| Flik | Innehåll |
|---|---|
| **Nu** | det som ska göras just nu: skriva handlingen, eller läsa de andras och skriva motargument |
| **Läget** | analysfrågan, händelsekort, fakta, indikatorer och tidigare drag |
| **Mitt** | aktörens mål, dolda mål och förmågekort |
| **Karta** | kartan, eller platserna om ni har en egen karta |

Prova en länk på en mobil innan gruppen kommer. Datorns adress kan ändras när den byter nätverk, så kopiera länkarna
på nytt på plats. Krånglar det finns en tabell i [avsnitt 9](#9-om-något-krånglar).

**Saknar någon en egen skärm?** Då skriver ni in handlingen åt den aktören i spelledarvyn. Det går att spela hela
spelet så.

## 2. Välj scenario

En **mall** är ett färdigt scenario som aldrig ändras när ni spelar. Varje gång ni startar den skapas en **omgång**: ett
helt spel från drag 1. "Omgång 2" är alltså det andra spelet på samma mall, inte drag 2.

![Mallar på startsidan, med knapparna Spela grundläge och Spela fullt läge](screenshots/mallar.png)

Appen har sex mallar. Börja med **Stormen över Västerö**. Fyra är kortare och visar varsin karta: kust, stad, gräns och
rutnät. **Spänning vid Norrvallsgränsen** är större och gjord för fullt läge.

### Göra ett eget

| | Nytt scenario | Importera scenario |
|---|---|---|
| Så gör ni | fyller i fyra steg i appen | skriver ett underlag som vanlig text |
| Passar när | ni vill börja snabbt | ni vill ha med allt, eller någon annan skriver scenariot |
| Händelsekort, indikatorer och startfakta | bara med AI-hjälpen | ja |
| Resultat | ett spel som startar direkt, eller en mall med AI-hjälpen | en mall |

**Nytt scenario:** 1) titel, bakgrund och analysfråga, 2) karta, 3) aktörer med mål, dolt mål, färg och förmågekort,
4) granska och starta. Inget sparas förrän ni startar, och sedan är aktörerna låsta.

**Importera:**

1. Klicka **Importera scenario**. Där finns en checklista och filerna ni behöver:
   [underlaget](frontend/public/mallar/underlag.txt) att fylla i, [ett ifyllt exempel](frontend/public/mallar/exempel.txt)
   och en instruktion som ni kan klistra in i en egen AI-tjänst.
2. Klistra in det ifyllda underlaget eller välj filen, och klicka **Granska underlaget**.
3. Kontrollera hur appen har tolkat det. Där kan ni också byta karta.
4. Klicka **Spara som mall**.

![Granskningen före import: scenariot, kartan med zoner och markörer](screenshots/granskning.png)

Granskningen visar dolda mål och markörer, så visa den inte på projektorn.

**Dela ett scenario:** **Exportera mall** på startsidan eller **Exportera scenario** under **Inställningar** i spelet sparar startläget som en fil att importera
igen. Det ni har spelat följer inte med. Filen innehåller dolda mål, så ge den inte till spelarna.

**Det här får plats:**

| Del | Antal |
|---|---|
| Aktörer | 2–4, med högst 4 förmågekort var |
| Karta | ö, kust, stad, gräns, rutnät, tomt rutnät eller tomt hexagonnät |
| Zoner | 3–5 på ö och kust, 3–6 på stad, gräns och rutnät. De tomma näten har platserna A1–H6 |
| Händelsekort | högst 15 |
| Indikatorer | högst 3 |
| Startfakta | högst 6 |
| Markörer | högst 20 |

## 3. Starta

Välj läge på mallen:

- **Spela grundläge:** handlingar, motargument, tärning, dolda mål och karta. Välj det första gången.
- **Spela fullt läge:** dessutom händelsekort, förmågekort, fakta, indikatorer och insikter.

Ni kan byta mitt i spelet med **Inställningar**, **Byt till fullt läge**, men inte gå tillbaka.

**Har ni en egen karta i rummet** kryssar ni i **Vi har en egen karta** innan ni startar. Appen visar då bara
platserna. Radar, dolda markörer och sparade förflyttningar finns inte, så skriv flyttarna i berättelsen.

**Ställ upp kartan** innan första handlingen är sparad. Till dess får allt flyttas fritt.

**Presentera för gruppen:** läs bakgrunden och analysfrågan, och gå igenom **Så spelar ni**, knappen till vänster. Säg hur många
drag ni tänker spela, och hur lång tid ni sparar till analysen.

## 4. Led ett drag

![Spelledarvyn: stegen överst, aktörerna och verktygen till vänster, handlingen i mitten, karta och läge till höger och huvudknappen längst ned](screenshots/spelledarvy.png)

| Var | Vad |
|---|---|
| Överst | de fem stegen i draget. Klicka på ett klart steg för att titta tillbaka |
| Till vänster | aktörerna, och under dem **Ingrip**, **Anteckningar**, **Tidigare drag** och **Så spelar ni** |
| I mitten | det som ska göras nu |
| Till höger | kartan, fakta och indikatorer. **Förstora** gör kartan större |
| Längst ned | **huvudknappen**, som tar er vidare. Bredvid finns ibland en länk för att gå vidare i förtid |

Det ni har börjat skriva finns kvar när ni byter aktör eller öppnar ett verktyg. Projektorn och spelarna ser samma fem steg.

### 1. Läget

Läs upp läget för gruppen. I fullt läge kan ni dra ett händelsekort. Klicka **Till handlingarna**.

### 2. Handlingar

Spelarna lämnar in från sina egna skärmar, eller så skriver ni in åt dem. På projektorn står bara vilka som är klara.

Klicka **Visa handlingarna för alla** när alla har lagt sina. Det går inte att ångra: handlingarna visas på projektorn, och
spelarna kan inte längre ändra dem. Saknas någon kan ni välja **Visa handlingarna ändå** och skriva varför. Draget väntar då
inte på den aktören.

### 3. Motargument

1. Låt aktören läsa upp sin handling och varför den borde lyckas.
2. Fråga de andra vad som talar emot.
3. Skriv in det med **Lägg till motargument**. Spelarna kan också skriva själva, med **Skriv motargument**. Det ser
   bara ni och den som skrev tills handlingen är avgjord.

Gå igenom alla handlingar innan ni avgör den första. Klicka sedan **Börja avgöra**.

### 4. Avgör en handling i taget

1. Räkna de starka argumenten på varje sida och skriv antalen. Säg högt varför, så att gruppen kan följa er.
2. Välj förmågekort som passar. Kort som spelaren har önskat är märkta **Önskas**.
3. Läs uträkningen bredvid huvudknappen. Den visar vad tärningarna måste ge.
4. Välj vem som slår. Valet ligger kvar till nästa handling.
   - **Digitala tärningar:** klicka **Slå tärningarna**, så slår appen.
   - **Egna tärningar:** klicka **Visa siffran**. Alla ser vad som läggs till slaget och vad ni behöver. Slå två tärningar
     på bordet, skriv in summan och klicka **Spara slaget**.

<p align="center"><img src="screenshots/avgorande.png" width="380" alt="Formuläret för avgörande med antal starka argument, förmågekort och uträkning"></p>

När siffran är visad är bedömningen låst. Avsluta därför diskussionen först. Blev något fel klickar ni **Ändra
bedömningen**.

Ett förmågekort är avstängt när det inte kan ändra summan, så att det inte förbrukas i onödan.

När handlingen är avgjord, gör det här innan ni går till nästa:

- **Berättelse:** skriv vad utfallet innebar. "Misslyckad" säger inget om följderna. **Hoppa över berättelsen** går också, och
  ni kan skriva den i sista steget.
- **Flytta markör:** klicka på knappen på den avgjorda handlingen, välj markör och klicka på kartan, som förstoras av sig själv. Ni kan också dra
  markören. Det finns ingen gräns för hur långt, men en orimlig flytt är ett bra motargument.

Markörerna är låsta tills en handling i draget är avgjord, och låses igen i nästa drag. Rätta därför fel innan ni går vidare.

### 5. Klart

Här står allt som hände i draget. Skriv berättelser som saknas och klicka **Starta drag 2**. Går ni vidare med oavgjorda
handlingar får de stämpeln **UTGICK** och räknas varken som lyckade eller misslyckade.

## 5. Verktygen i fullt läge

### Händelsekort

Klicka **Dra kort** i steget Läget. Kortet går att lägga tillbaka tills den första handlingen är avgjord, sedan är
leken låst till nästa drag.

### Fakta

Fakta står under **Läget** till höger.
När en handling lyckas, öppna **Vad blev sant?** på kortet och skriv det, till exempel "Hamnen har el". Stämmer ett
äldre faktum inte längre upphäver ni det på samma ställe. Kom det från något annat än en handling klickar ni **Ändra** vid Läget och **Lägg till faktum**.

**Så blir ett faktum +1:**

1. Spelaren använder faktumet i sitt argument och väljer det under **Stöds av fakta**.
2. Ni bedömer argumentet. Är det starkt räknar ni med det. Det är där plusset kommer.

Ett argument som bygger på två fakta är fortfarande ett argument, alltså högst +1.

### Indikatorer

Efter ett avgörande öppnar ni **Påverkan på läget**, väljer −2 till +2 och skriver varför. Även en misslyckad
handling kan påverka. Kom ändringen av något annat, till exempel ett händelsekort, klickar ni **Ändra** vid Indikatorer och **Justera**.

| Värde | 0–3 | 4–6 | 7–10 |
|---|---|---|---|
| När högt är bra, till exempel förtroende | Dåligt | Osäkert | Bra |
| När högt är dåligt, till exempel oro | Bra | Osäkert | Dåligt |

När en mätare når **Bra** eller **Dåligt** föreslår appen ett faktum. Spara det, skriv om det eller hoppa över.
Kedjan är: handling → indikator → faktum → argument → slag.

### Radar och dolda markörer

- **Radar:** klicka på en markör för att se vad som är nära.
- **Dold markör:** har streckad ram och syns bara för er och aktören som äger den. Klicka på den och välj **Bekräfta
  position** när de andra har upptäckt den. **Dölj** gör den osynlig igen.

<p align="center"><img src="screenshots/karta.png" width="640" alt="Kartan med radarring runt en markör. Falska konton är en dold markör med streckad ram"></p>

### Insikter

**Markera insikt** (glödlampan) sparar en insikt, risk eller fråga medan ni spelar. Knappen finns på handlingarna och under **Anteckningar**. De samlas i efterhandsanalysen.
Bara ni ser dem under spelet.

## 6. När något oväntat händer

Appen stoppar er inte. Säger en regel nej visas varför, och knappen **Gör ändå**. Varje ingrepp kräver en motivering, som
alla ser i efterhandsanalysen. Skriv därför inget hemligt. Projektorn visar bara "Spelledaren har ingripit".

**Ändra ett avgörande**

| Ni vill | Gör så här |
|---|---|
| Justera summan | Öppna **Spelledarens ingrepp** vid avgörandet, välj −3 till +3 |
| Bestämma utfallet utan tärning | Samma ställe, välj Lyckad eller Misslyckad |
| Rätta ett felskrivet slag | **Återöppna avgörande** på handlingen. Siffran finns kvar, skriv in rätt slag |
| Göra om ett avgörande | **Återöppna avgörande** på handlingen, i samma drag. Ta först bort fakta och indikatorändringar som följde av den |
| Ge tillbaka ett förmågekort | Klicka på det använda kortet hos aktören |

**Lägga till något nytt: knappen Ingrip till vänster**

| Val | Vad som händer |
|---|---|
| Ny händelse | Ett eget händelsekort dras direkt |
| Ny markör | En markör på kartan, synlig för alla eller dold |
| Ny aktör | En part som ni själva styr. Den får ingen spelarlänk |
| Spelledarhändelse | Något händer utan att höra till en handling. Kan skapa ett faktum och ändra en indikator |

<p align="center"><img src="screenshots/ingrip.png" width="640" alt="Rutan Ingrip med en spelledarhändelse"></p>

Det ni lägger till hör bara till den här omgången. Mallen ändras aldrig.

**Det här går inte att gå förbi:** en tom kortlek, en annan aktörs kort, en fjärde indikator, värden utanför
mätarnas skala och avgöranden från tidigare drag. Rätta ett äldre drag med en spelledarhändelse.

**Börja om:** **Nollställ scenariot** under **Inställningar** tar er till drag 1. Handlingar, insikter, slutsatser och allt från Ingrip
tas bort, och det går inte att ångra. Spelarnas länkar och era anteckningar finns kvar. Vill ni behålla spelet startar ni en ny
omgång i stället.

## 7. Avsluta och analysera

Öppna **Inställningar** och **Visa efterhandsanalys (AAR)**. Räkna med att samtalet här tar tid, det är spelets egentliga resultat.

1. **Avslöja dolda mål** och bedöm varje mål: uppnått, delvis eller inte uppnått.
2. **Gå igenom dragen.** Sidan visar alla handlingar, slag, kort, förflyttningar, ingrepp och hur indikatorerna ändrades.
3. **Diskutera:**
   - Vilka argument återkom, och vilka höll inte?
   - Vilken händelse ställde till mest problem, och varför?
   - Vad hade kunnat förberedas före krisen?
4. **Skriv slutsatserna** och spara dem, så att de kommer med i presentationen.
5. **Avsluta omgång.** Den flyttas till Avslutade omgångar på startsidan och går att öppna igen.

### Visa och spara

| Knapp | Ger |
|---|---|
| **Presentera** | Helskärm. Bläddra med piltangenterna, Esc går tillbaka |
| **Spara som PDF** | Webbläsarens utskrift, välj att spara som PDF |
| **Ladda ner PowerPoint** | En fil att ändra i. De hela argumenten står i anteckningarna |
| **Ladda ner Markdown** | Samma innehåll som text |

![Bild ur presentationen: indikatorernas utveckling som diagram](screenshots/presentation-indikatorer.png)

- **Vändpunkter** är appens urval: handlingar som avgjordes utan tärning, sedan de med störst plus eller minus. Prata om
  ni håller med.
- **Metod och begränsningar** säger vad spelet inte visar. Ni kan ändra texten.
- **Personnamn:** appen frågar aldrig efter spelarnas namn. Skriver någon ett namn i en handling syns det på bilden.

**Ta bort** på startsidan raderar en omgång för gott. Mallen finns kvar.

## 8. AI-hjälpen (valfri)

Hela spelet fungerar utan AI. AI:n avgör aldrig något och ser aldrig de dolda målen under spelet.

**Slå på den:** klistra in en API-nyckel från [Claude Console](https://platform.claude.com) efter
`ANTHROPIC_API_KEY=` i `backend/.env`. Välj sedan modell under **Inställningar**, **AI och kostnad**. **Ingen AI** döljer knapparna.

**Vad den kostar:** bara när ni klickar på en AI-knapp. Priset står bredvid. När månadens tak är nått, 50 kr om ni inte
ändrar det, svarar AI:n inte och spelet fortsätter som vanligt. Se [KOSTNADER.md](KOSTNADER.md).

**Skriv inga känsliga uppgifter.** Texterna skickas till Anthropic.

| När | Vad AI:n gör | Vad ni gör |
|---|---|---|
| Före spelet | **Fyll i resten** och **Skapa detaljerna** i Nytt scenario. Det ni själva har skrivit ändras aldrig | Läs igenom allt, även de dolda målen |
| Vid avgörandet | **Fråga AI-rådgivaren** föreslår hur många argument som är starka, och varför | Bedöm själva. Säger den 0 för och 0 mot hittade den inget starkt argument |
| Efter slaget | **Föreslå text med AI** skriver ett utkast till berättelsen | Ändra och spara |
| Efter spelet | **Skapa AI-analys** skriver en del per aktör, lärdomar och ett förslag till svar | Godkänn, ändra eller stryk varje del |

### AI-underlaget

Under **AI och kostnad** kan ni skriva vad AI:n behöver veta om platsen och resurserna, och vad som är ett
starkt argument i ert scenario. Håll det till en sida, för varje klick betalar för texten. Skriv inga dolda mål där.

### AI-analysen

Avsluta omgången och avslöja de dolda målen först. Prata helst igenom spelet själva innan ni läser vad AI:n skriver.

<p align="center"><img src="screenshots/ai-analys.png" width="720" alt="AI-analysen som utkast, med hänvisningar till drag och knapparna Godkänn, Ändra och Stryk"></p>

- Varje påstående säger vilket drag det bygger på. Appen tar bort påståenden om drag som inte finns, men kan inte avgöra om resten
  stämmer. Jämför med händelseförloppet.
- Bara godkända delar kommer med i presentationen. De har en egen färg och etiketten **AI-analys**.
- Analysen sparas, så ni betalar en gång. **Gör om hela analysen** kostar igen och ersätter alla delar.
- AI:n får inte motiveringarna till era ingrepp.

### Håller ni med AI:n?

**Hur ofta höll ni med AI:n?** på mallen visar hur ofta ni räknade samma antal starka argument. Det säger om ni är överens, inte vem
som har rätt. Är ni sällan överens hjälper det ofta att skriva tydligare kriterier i AI-underlaget.

## 9. Om något krånglar

### Starta appen

| Det här händer | Gör så här |
|---|---|
| `uvicorn: command not found` eller `pytest: command not found` | Den virtuella miljön är inte aktiverad i det fönstret. Kör `source .venv/Scripts/activate` i mappen `backend` |
| `Could not import module "main"` | Ni står i fel mapp. Gå till `backend` |
| "Ingen kontakt med backend", eller fel 502 | Backend är inte igång. Starta den i ett eget fönster och ladda om sidan |
| Sidan är blank | Ladda om med F5. Hjälper inte det, stoppa frontend med Ctrl+C och starta igen |
| Appen frågar efter spelledarkoden igen | Koden har ändrats. Titta i `backend/.env`, eller i terminalen om raden är tom |

### Spelarlänkarna

| Det här händer | Gör så här |
|---|---|
| Sidan laddar länge och ger upp | Brandväggen stoppar troligen. Öppna Windows-säkerhet, **Brandvägg och nätverksskydd**, **Tillåt en app genom brandväggen** och kryssa i Node.js för privata nätverk |
| Fortfarande stopp | Kontrollera att wifi-nätet är inställt som **Privat** i Windows |
| Fel adress i länken | Välj en annan adress under **Bjud in spelare** och kopiera igen |
| Inget hjälper på ett gäst- eller skolnät | Nätet kan blockera trafik mellan enheter. Dela ett nät från en mobil och anslut alla till det |
| "Länken gäller inte" | Hela länken kom inte med. Kopiera den på nytt |
| "Omgången finns inte längre" | Omgången är borttagen. Starta en ny och skicka nya länkar |

### Bra att veta

- Allt sparas i `backend/wargame.db` på spelledarens dator. Kopiera filen om ni vill ha en säkerhetskopia, när backend är stoppad.
- Projektorvyn går att öppna från en annan dator: `http://<spelledarens adress>:5173/#/scenarios/1/projektor`. Siffran är
  omgångens nummer, samma som i er adressrad.
- Ljudet för tärningar och kort stängs av under **Inställningar** i spelet, eller uppe till höger på startsidan.
