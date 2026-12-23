# Guide för spelledaren

Så leder ni ett spel med appen, i den ordning ni gör det. Reglerna står i [SPELREGLER.md](SPELREGLER.md), och hur
appen installeras står i [README](README.md#kom-igång).

| Före spelet | Under spelet | Efter spelet |
|---|---|---|
| [1. Förbered rummet](#1-förbered-rummet) | [4. Led ett drag](#4-led-ett-drag) | [6. Avsluta och analysera](#6-avsluta-och-analysera) |
| [2. Välj scenario](#2-välj-scenario) | [5. När något oväntat händer](#5-när-något-oväntat-händer) | |
| [3. Starta spelet](#3-starta-spelet) | | |

När det behövs: [7. AI-hjälpen](#7-ai-hjälpen-valfri) och [8. Om något krånglar](#8-om-något-krånglar).

**Första gången?** Läs gärna [Ditt första spel](FORSTA-SPELET.md) (finns också på startsidan), eller gör så här:

1. Klicka **Spela exemplet: Stormen över Västerö** på startsidan. Det startar i grundläge.
2. Klicka **Visa projektorn** och dra fönstret till projektorn.
3. Klicka på **huvudknappen** längst ned till höger. Den säger alltid vad som är nästa steg.

Mer behövs inte. Ni kan skriva in allas handlingar själva, utan spelarlänkar.

# Före spelet

## 1. Förbered rummet

### Vem ser vad?

| Vem | Kommer in med | Ser och gör |
|---|---|---|
| **Spelledare** | spelledarkoden | allt; styr steg, avslöjande, tärning och ingrepp |
| **Sekreterare** *(valfri)* | omgångens sekreterarlänk (`#/sekreterare/...`) | full insyn i omgången; skriver in handlingar, motargument, berättelser, fakta, indikatorer, insikter, delade anteckningar, slutsatser, åtgärder samt flyttar och ritar på kartan. Byter aldrig steg, avslöjar inte och slår inte tärning |
| **Spelare (skrivare)** | aktörens spelarlänk (`#/spela/...`) | det gemensamma läget, aktörens dolda mål, kort, dolda markörer och handlingar; lämnar in handlingar, motargument och avslutningssvar |
| **Lagmedlem (läsvy)** *(valfri)* | aktörens läslänk (`#/lag/...`) | samma vy som spelaren (inkl. dolda mål, kort, dolda markörer och karta), men helt utan skrivformulär — 100 % läsning |
| **Publik** | ingen kod | startsidan och projektorn |

Koderna finns för att ingen ska öppna fel vy av misstag. Vid lokal körning är trafiken inte krypterad, så använd ett
nätverk ni litar på (eller kör bakom HTTPS på egen server, se [DRIFT.md](DRIFT.md)). Mer står i
[SÄKERHET.md](SÄKERHET.md).

### Spelledarkoden

Startfilen skapar koden och loggar in er, så ni behöver normalt aldrig skriva den. Webbläsaren minns den.

Koden står efter `GM_CODE=` i filen `backend/.env`. Ni behöver den om ni öppnar er vy i en annan webbläsare.

- **Ändra koden:** skriv en ny i filen och spara. Använd minst 12 tecken: a–z, siffror och bindestreck.
- **Logga in igen:** stäng det svarta fönstret och dubbelklicka på startfilen.

### Projektorn

1. Anslut projektorn och **utöka** skrivbordet (Windows + P, "Utöka"). Speglar ni skärmen ser alla er vy.
2. Klicka **Visa projektorn** i spelet och dra fönstret till projektorn. F11 ger helskärm.

Projektorn följer med av sig själv inom några sekunder och har bara två egna reglage: ljudet i nedre högra hörnet och knappen **Förstora** bredvid **Karta**. Klicka **Förstora** när hela rummet behöver se kartan tydligt — det fungerar på både inbyggda kartor och egna uppladdade kartbilder — och stäng med **Förminska**, ett klick utanför kartan eller `Esc`.

![Förstorad karta på projektorn med zoner, aktörsmarkörer, taktiska kartritningar och knappen Förminska uppe till höger](screenshots/projektor-karta.png)

### Ljudet

Ljuden hörs från projektorn: när ett kort dras, när alla har lämnat in, när handlingarna visas, när siffran visas före egna
tärningar, vid slag och utfall, när en markör flyttas, vid ingrepp och när ett nytt drag börjar. Inget ljud säger något som
inte också syns.

1. Klicka **Klicka för ljud** i projektorns nedre högra hörn. Webbläsaren kräver det, även när sidan har laddats om.
2. Ställ in **Volym** på samma ställe. Den finns också under **Inställningar** i er vy.

**Byta enhet:** kryssa i **Spela ljud här** under **Inställningar**. Då hörs ljuden från er vy, och projektorn på samma dator
tystnar. Står projektorn på en annan dator stänger ni av ljudet där med **Ljud på**. Ha bara ett projektorfönster öppet,
annars hörs ljuden dubbelt.

Spelarnas skärmar ger bara ett svagt ljud när den egna handlingen är inlämnad. Det stängs av direkt i sidhuvudet uppe till höger (**Ljud på**).

### Spelarnas skärmar, lagmedlemmar och sekreterare

1. Anslut alla enheter till samma wifi (eller öppna appens HTTPS-adress om ni kör på egen server, se [DRIFT.md](DRIFT.md)).
2. Vid lokal körning startar ni appen med **`starta-med-spelare`**. Med `starta` når bara er egen dator den.
3. Frågar Windows om Python får använda nätverket, välj **Tillåt** för privata nätverk.
4. Klicka **Bjud in spelare** bland verktygen till vänster. Den finns där under hela spelet.
5. Klicka **Visa QR-kod** vid en aktör och låt spelaren skanna den med mobilens kamera. Eller klicka **Kopiera länk** och
   skicka länken.
6. **Flera personer i samma lag?** Utse en skrivare som får den vanliga spelarlänken ovan. Fäll sedan ut
   **Flera i laget? Visa läslänk** under aktören för att ge övriga i laget egna skärmar (`#/lag/...`) med karta, dolda
   mål, förmågekort och handlingar i rent läsläge, så att laget diskuterar runt bordet utan att flera skriver över varandra.
7. **Två som leder övningen?** Längst ned i samma ruta finns **Sekreterare (valfritt)** (`#/sekreterare/...`). Med en
   sekreterare på en andra laptop slipper spelledaren vara flaskhals i steg 3–4 — sekreteraren renskriver berättelser,
   motargument, fakta, indikatorer, insikter, delade anteckningar, slutsatser och åtgärder samt flyttar och ritar på
   kartan, medan spelledaren äger flödet, samtalet och tärningen. Leder du spelet ensam hoppar du bara över den länken.
8. Be spelarna kontrollera att rätt aktör står överst.

<p align="center"><img src="screenshots/bjud-in.png" width="560" alt="Dialogen Bjud in spelare med spelarlänkar, utfälld läslänk för flera i samma lag och den valfria sekreterarlänken längst ned"></p>

<p align="center"><img src="screenshots/sekreterare.png" width="760" alt="Sekreterarvyn i drag 1: aktörsflikar, växeln Egna skärmar / Skriv på denna skärm, aktörens kort och karta med taktiska ritningar"></p>

Varje QR-kod är en personlig nyckel. Visa den på er skärm, aldrig på projektorn.

Prova en kod på en mobil innan gruppen kommer. Vid lokal körning kan datorns adress ändras när den byter nätverk, så
bjud in på nytt på plats. På skol- och arbetsplatsnätverk blockeras ibland trafik mellan enheter — dela då internet
(hotspot) från en mobil och anslut datorn och spelarnas mobiler dit, eller kör via egen server ([DRIFT.md](DRIFT.md)).
Körs appen på en egen domän med HTTPS använder **Bjud in spelare** automatiskt den adressen i länkar och QR-koder.

**Spelarblad på papper:** under **Inställningar** i spelet finns **Skriv ut spelarblad**, som skriver ut en A4-sida med
spelets fråga och de fem stegen åt spelarna (aldrig dolda mål eller koder).

## 2. Välj scenario

En **mall** är ett färdigt scenario som aldrig ändras. Varje gång ni startar den skapas en **omgång**: ett helt spel från
drag 1. "Omgång 2" är alltså det andra spelet på samma mall, inte drag 2.

![Mallar på startsidan. Kortet för Stormen över Västerö är öppet och visar knapparna Spela grundläge, Spela fullt läge och Anpassa som eget scenario](screenshots/mallar.png)

Klicka på ett kort för att öppna det. Där väljer ni läge och startar — eller klickar på **Anpassa som eget scenario**
om ni vill utgå från mallen, byta orts- eller aktörsnamn och lägga in er egen organisations kontext direkt i
femstegsguiden.

**Ändra en egen mall:** egna mallar har knappen **Redigera**. Mallen öppnas i samma fem steg med allt ifyllt. I sista
steget sparar **Spara ändringarna** över mallen, och **Spara som ny mall** behåller originalet. Bara nya omgångar får
ändringarna. Omgångar som redan är startade ändras inte, och de hör fortfarande till mallen även om ni byter titel. Starta
ett nytt spel från mallkortet när ändringarna är sparade. Inbyggda mallar går inte att ändra, men Anpassa ger en egen kopia
som ni sedan kan redigera.

![Ett öppet kort för en egen mall med knapparna Redigera, Anpassa som eget scenario, Exportera mall och Ta bort mall](screenshots/egen-mall.png)

Börja med **Stormen över Västerö** (intro i grundläge). Övriga mallar täcker allt från kortare övningar (**Systemfelet**,
**Mörkt i Kvarnstad**, **Oljan vid Klippevik**) till större scenarier gjorda för fullt läge (**Låsta system i Almvik**,
**Brus före beslutet**, **Tystnad i nätet** och **Spänning vid Norrvallsgränsen**).

### Göra ett eget

| | Anpassa en färdig mall | Nytt scenario | Importera scenario |
|---|---|---|---|
| Så gör ni | klickar **Anpassa som eget scenario** på ett mallkort och ändrar i femstegsguiden | fyller i fem steg i appen från grunden | skriver ett underlag som vanlig text |
| Passar när | ni gillar en befintlig mall men vill lägga in egna namn, platser eller mål | ni vill bygga ett helt eget case, gärna med AI-hjälp | ni har texten klar, eller någon annan skriver scenariot |
| Händelsekort, indikatorer och startfakta | ja, förifyllda och fria att ändra | ja, i steg 4 | ja |
| Resultat | ett nytt spel eller en ny egen mall | ett spel som startar direkt, eller en mall | en mall |

**Nytt scenario:**

| Steg | Vad ni fyller i |
|---|---|
| 1 Scenario | Titel, bakgrund, analysfråga och valfri tidsram (t.ex. hur långt ett drag är). Bara titeln krävs |
| 2 Karta | Välj en av de sju inbyggda kartorna (och namnge zonerna), ladda upp en **egen kartbild** (PNG, JPG eller WebP, max 5 MB, med rutnät A1–H6, hexagonnät A1–H6 eller fri yta), eller välj ingen karta. Plats och kamera i ett foto tas bort. Är bilden längre än 6000 px på någon led varnar appen för att den kan bli trög i mobilerna, men sparar den ändå |
| 3 Aktörer | Två till sex aktörer med mål, dolda mål och förmågekort |
| 4 Detaljer | Händelsekort, indikatorer, startfakta, markörer och underlag till AI-rådgivaren. Allt är valfritt |
| 5 Granska och starta | Läs igenom allt och välj läge. Klicka **Starta spelet**, eller **Spara som mall** för att kunna spela flera gånger |

- **Föreslå med AI** finns i steg 1 till 4 och fyller bara i det som är tomt. I steg 4 har varje del en egen knapp.
  Saknas API-nyckel visas i stället en genväg till **Öppna AI-inställningar** direkt i steget.
- **Gör om med AI** ersätter det som finns. Skriv gärna vad som ska bli annorlunda, till exempel "mer om sjukvården".
- **Ångra** längst ned tar tillbaka det senaste, även det AI:n skrev.

![Nytt scenario, steg 2: sju inbyggda kartor, Egen kartbild och Ingen karta i appen](screenshots/nytt-scenario.png)

![Egen uppladdad kustkarta med rutnät A1–H6 och aktörsmarkörer i förstorad vy](screenshots/egen-karta.png)

![Indikatorerna i steg 4: en ifylld indikator, och rutan för att göra om med AI med önskemålet Mer om sjukvården](screenshots/nytt-scenario-detaljer.png)

Inget sparas förrän ni startar eller sparar en mall. Laddar ni om sidan innan dess försvinner texten. När spelet har startat
är aktörerna låsta.

**Importera:**

1. Klicka **Importera scenario**. Där finns en checklista,
   [ett underlag att fylla i](frontend/public/mallar/underlag.txt), [ett ifyllt exempel](frontend/public/mallar/exempel.txt)
   och en instruktion till en egen AI-tjänst.
2. Klistra in det ifyllda underlaget eller välj filen, och klicka **Granska underlaget**.
3. Kontrollera hur appen har tolkat det. Där kan ni också byta karta med **Byt karta** — till en annan inbyggd karta eller en egen uppladdad kartbild (PNG, JPG eller WebP).
4. Klicka **Spara som mall**.

![Granskningen före import: scenariot, kartan med zoner och markörer samt knappen Byt karta](screenshots/granskning.png)

Granskningen visar dolda mål och markörer, så visa den inte på projektorn.

**Dela ett scenario:** **Exportera mall** på startsidan, eller **Exportera scenario** under **Inställningar** i spelet,
sparar startläget som en fil att importera. Det ni har spelat följer inte med. Filen innehåller dolda mål, så ge den inte
till spelarna.

| Det här får plats | Antal |
|---|---|
| Aktörer | 2–6, med högst 4 förmågekort var |
| Karta | ö, kust, stad, gräns, rutnät, tomt rutnät, tomt hexagonnät eller egen uppladdad kartbild (PNG, JPG, WebP, max 5 MB) |
| Zoner | 3–5 på ö och kust, 3–6 på stad, gräns och rutnät. De tomma näten har platserna A1–H6 |
| Händelsekort, markörer | högst 15, högst 20 |
| Indikatorer, startfakta | högst 3, högst 6 |

## 3. Starta spelet

**Välj läge på mallen.** Reglerna är desamma.

- **Spela grundläge:** handlingar, motargument, tärning, dolda mål och karta. Välj det första gången.
- **Spela fullt läge:** dessutom graderat utfall, samordning, händelsekort, förmågekort, fakta, indikatorer och insikter.

Ni kan byta till fullt läge mitt i spelet, under **Inställningar**, men inte tillbaka.

**Egen karta i rummet eller egen bild i appen?** Kryssa i **Vi har en egen karta** innan ni startar om ni spelar på en fysisk karta på bordet — appen visar då bara platserna, och radar, dolda markörer och sparade förflyttningar stängs av. Vill ni i stället använda en egen bild i appen på en befintlig mall kan ni ladda upp, byta eller ta bort kartbild (och växla mellan rutnät, hexagonnät och fri yta) under **Inställningar → Egen kartbild** när spelet är igång.

**Innan första handlingen:**

1. Ställ upp kartan. Till dess att första handlingen är sparad får allt flyttas fritt.
2. Läs bakgrunden och analysfrågan för gruppen, och gå igenom **Så spelar ni**, knappen till vänster.
3. Säg hur många drag ni tänker spela, och hur lång tid ni sparar till analysen.

# Under spelet

## 4. Led ett drag

![Spelledarens vy: dragnummer, tidsetikett och timer överst, aktörer och verktyg till vänster, en avgjord samordnad handling i mitten, karta med ritningar, fakta och indikatorer till höger](screenshots/spelledarvy.png)

| Var | Vad |
|---|---|
| **Överst** | de fem stegen i draget. Klicka på ett klart steg för att titta tillbaka |
| **Till vänster** | **Aktörer**, och under dem **Verktyg** (**Bjud in spelare**, **Ingrip**, **Anteckningar**, **Tidigare drag** och **Så spelar ni**) |
| **I mitten** | det som ska göras nu |
| **Till höger** | kartan, och i fullt läge även fakta och indikatorer |
| **Längst ned** | **huvudknappen**. Bredvid finns ibland en länk för att gå vidare i förtid |

Det ni har börjat skriva finns kvar när ni byter aktör eller öppnar ett verktyg. Projektorn och spelarna ser samma fem steg.

### 1. Läget

![Steg 1: tid i krisen, händelsekortet Viralt filmklipp, karta, fakta och knappen Till handlingarna](screenshots/steg1-laget.png)

Läs upp läget för gruppen. Under **Tid i krisen (valfritt)** kan ni skriva en kort tidsetikett för draget (t.ex. *Dag 1,
kl. 18–22* eller *Vecka 2*), som då syns bredvid dragnumret på projektorn, hos spelarna och i efterhandsanalysen. I
sidhuvudet finns också **Timer** för en valfri mjuk nedräkning på projektorn och hos spelarna — den låser aldrig
inlämningen vid `00:00`.

**Fullt läge:** klicka **Dra kort** om ni vill att något oväntat händer. Kortet går att lägga tillbaka tills den första
handlingen är avgjord.

### 2. Handlingar

Högst upp i steget finns växeln **Egna skärmar** | **Skriv på denna skärm** (valet sparas per omgång):

- **Egna skärmar** *(förval när spelarnätverket är på)*: ni ser en lugn inlämningsstatus utan tomma spelarformulär som
  stjäl fokus. Om en enstaka deltagares mobil strular finns knappen **Skriv in handling åt …** direkt under aktören.
  Improviserade aktörer som spelledaren styr själv visar fortfarande formuläret direkt.
- **Skriv på denna skärm** *(förval när appen startats med `starta.bat` utan spelarnätverk)*: handlingsformulären ligger
  öppna direkt för aktör efter aktör, så att ni snabbt kan skriva in muntliga drag eller papperslappar. (Samma växel
  finns i sekreterarvyn.)

På projektorn står bara vilka som är klara. I **fullt läge** kan två aktörer som vill samordna sina drag prata kort
ihop sig i rummet och välja varandra under **Samordning** innan de lämnar in (högst en partner per drag – appen
skickar ingen avisering, och **Timer** i sidhuvudet hjälper er hålla tempot).

Klicka **Visa handlingarna för alla** när alla har lagt sina (kräver ett extra bekräftelseklick så att inget avslöjas av
misstag). Det går inte att ångra: handlingarna visas på projektorn, och spelarna kan inte längre ändra dem. Saknas någon
kan ni välja **Visa handlingarna ändå** och skriva varför. Draget väntar då inte på den aktören.

### 3. Motargument

![Steg 3: kommunens handling med argument för och motargument, och knappen Börja avgöra](screenshots/steg3-motargument.png)

Gå igenom alla handlingar innan ni avgör den första:

1. Låt aktören läsa upp sin handling och varför den borde lyckas.
2. Fråga de andra vad som talar emot.
3. Skriv in det med **Lägg till motargument**. Spelarna kan också skriva själva. Det ser bara ni och den som skrev
   tills handlingen är avgjord.

### 4. Avgör

![Steg 4: antal starka argument, samordning +1 och summan bredvid knappen Slå tärningarna](screenshots/steg4-avgor.png)

**Före slaget:**

1. Räkna de starka argumenten på varje sida och skriv antalen. Säg högt varför, så att gruppen kan följa er.
2. **Fullt läge:** har två aktörer valt varandra under **Samordnad med** i samma drag visas rutan **Godkänn samordning (+1)** — bocka i den om handlingarna faktiskt drar åt samma håll i sak. Välj också förmågekort som passar. Kort som spelaren har önskat är märkta **Önskas**. Ett kort som inte kan ändra
   summan är avstängt, så att det inte förbrukas i onödan.
3. Läs summan bredvid huvudknappen. Den visar vad tärningarna måste ge.
4. Slå. Valet av tärningar ligger kvar till nästa handling.
   - **Digitala tärningar:** klicka **Slå tärningarna**, så slår appen.
   - **Egna tärningar:** klicka **Visa siffran**, så ser alla vad ni behöver. Slå två tärningar på bordet, skriv in summan
     och klicka **Spara slaget**. När siffran visas är bedömningen låst. Blev något fel klickar ni **Ändra bedömningen**.

**Efter slaget:**

- **Berätta** vad utfallet innebar och skriv det kort. "Misslyckad" säger inget om följderna. I **fullt läge** visar appen
  efter slaget en femstegsskala — från **Bakslag** (≤ 4) till **Klar framgång** (10+) — med den aktuella nivån upplyst.
  Skalan ändrar inte slaget eller modifieraren, utan visar vad som tillförs i sammanfattningen av utfallet (extra fördel,
  bieffekt eller bakslag). **Hoppa över berättelsen** går också, och ni kan skriva den i sista steget.
- **Flytta markör:** klicka på knappen på handlingen, välj markör och klicka på kartan. Det finns ingen gräns för hur
  långt, men en orimlig flytt är ett bra motargument.
- **Rita på kartan:** klicka på **Rita** ovanför kartan (fungerar i både grundläge och fullt läge) för att dra en **Pil**, **Spärrlinje**, **Område** eller sätta ut ett **Kryss ✕** med valfri kort etikett (högst 15 samtidigt). Ritningarna syns på projektorn, hos spelarna och på slutkartan i efterhandsanalysen, och rensas vid nollställning.

Markörerna är låsta tills en handling i draget är avgjord, och låses igen i nästa drag. Rätta därför fel innan ni går vidare.

### 5. Klart

![Steg 5: sammanfattning av draget med graderade utfall, kartritningar, fakta och knappen Starta drag 2](screenshots/steg5-klart.png)

Här står allt som hände i draget. Skriv berättelser som saknas, fyll vid behov i en **Tidsetikett** för nästa drag och klicka **Starta drag 2**. Är ni färdiga med hela spelet klickar ni
**Avsluta spelet** bredvid, se [Avslutningen](#6-avslutningen).

Avslutar ni draget med oavgjorda handlingar får de stämpeln **UTGICK** och räknas varken som lyckade eller misslyckade.

### Ta en paus

Öppna **Tidigare drag** och klicka **Analysen hittills**. Där ser ni utfall per aktör, indikatorernas utveckling och insikterna så
långt. Spelet avslutas inte, och dolda mål går inte att avslöja därifrån. **Tillbaka till spelet** finns överst.

Ta pausen mellan dragen om ni visar sidan för gruppen. Mitt i ett drag syns även handlingar som ni inte har avslöjat än.

### Håll läget uppdaterat (fullt läge)

**Fakta.** När en handling lyckas, öppna **Fakta – vad blev sant?** på handlingen och skriv det, till exempel "Hamnen har el".
Där upphäver ni också fakta som inte längre stämmer. Kom det från något annat klickar ni **Ändra** vid **Fakta** under kartan.

> **Så blir ett faktum +1:** spelaren använder det i sitt argument och väljer det under **Stöds av fakta**. Är argumentet
> starkt räknar ni med det. Ett argument som bygger på två fakta är fortfarande ett argument, alltså högst +1.

**Indikatorer.** Öppna **Indikatorer – påverkan på läget** på den avgjorda handlingen, välj −2 till +2 och skriv varför. Även en misslyckad handling
kan påverka. Kom ändringen av något annat klickar ni **Ändra** vid Indikatorer och **Justera**.

| Värde | 0–3 | 4–6 | 7–10 |
|---|---|---|---|
| När högt är bra, till exempel förtroende | Dåligt | Osäkert | Bra |
| När högt är dåligt, till exempel oro | Bra | Osäkert | Dåligt |

När en indikator når **Bra** eller **Dåligt** föreslår appen ett faktum. Spara det, skriv om det eller hoppa över.

**Radar och dolda markörer.** Klicka på en markör för att se vad som är nära. En markör med streckad ram syns bara för er och
aktören som äger den. Klicka på den och välj **Bekräfta position** när de andra har upptäckt den.

<p align="center"><img src="screenshots/karta.png" width="600" alt="Kartan över Västerö med fem zoner, aktörsmarkörer och den dolda markören Falska konton med streckad ram"></p>

**Anteckningar.** Skriv det ni vill minnas och klicka på **Spara anteckning**. Varje anteckning hamnar i listan under, med
den nyaste först. Där går den att ändra och ta bort. Bara ni ser anteckningarna, och de kommer aldrig med i analysen.

**Insikter.** **Markera insikt** sparar en lärdom, risk eller fråga till analysen. Knappen finns på handlingarna och under
**Anteckningar**, där alla insikter från spelet också går att ändra. Bara ni ser dem under spelet.

## 5. När något oväntat händer

Appen stoppar er inte. Säger en regel nej visas varför, och knappen **Gör ändå**. Varje ingrepp kräver en motivering, som
alla ser i efterhandsanalysen. Skriv därför inget hemligt. Projektorn visar bara "Spelledaren har ingripit".

**Ändra ett avgörande**

| Ni vill | Gör så här |
|---|---|
| Justera summan | Öppna **Spelledarens ingrepp** före slaget, välj −3 till +3 |
| Bestämma utfallet utan tärning | Samma ställe, välj Lyckad eller Misslyckad |
| Göra om ett avgörande, eller rätta ett felskrivet slag | **Återöppna avgörande** på handlingen, i samma drag. Ta först bort fakta och indikatorändringar som följde av den |
| Ge tillbaka ett förmågekort | Klicka på steget **Handlingar** överst, välj aktören och klicka på det använda kortet |

**Lägga till något nytt: knappen Ingrip**

<p align="center"><img src="screenshots/ingrip.png" width="560" alt="Ingrip med en spelledarhändelse: vad som händer, nytt faktum, ändrad indikator och motivering"></p>

| Val | Vad som händer |
|---|---|
| Ny händelse | Ett eget händelsekort dras direkt |
| Ny markör | En markör på kartan, synlig för alla eller dold |
| Ny aktör | En part som ni själva styr. Den får ingen spelarlänk |
| Spelledarhändelse | Något händer utan att höra till en handling. Kan skapa ett faktum och ändra en indikator |

Det ni lägger till hör bara till den här omgången. Mallen ändras aldrig.

**Det här går inte att gå förbi:** en tom kortlek, en annan aktörs kort, en fjärde indikator, värden utanför
indikatorernas skala och avgöranden från tidigare drag. Rätta ett äldre drag med en spelledarhändelse.

**Börja om:** **Nollställ scenariot** under **Inställningar** tar er till drag 1. Handlingar, insikter, slutsatser och allt från
Ingrip tas bort, och det går inte att ångra. Spelarnas länkar och era anteckningar finns kvar. Vill ni behålla spelet
startar ni en ny omgång i stället.

# Efter spelet

## 6. Avslutningen

Klicka **Avsluta spelet** i steget **Klart** och sedan **Ja, avsluta spelet**. Ni kommer direkt till efterhandsanalysen, och
projektorn visar att spelet är slut. Räkna med att samtalet här tar tid, det är spelets egentliga resultat.

Måste ni sluta mitt i ett drag finns **Avsluta spelet** också uppe till höger, i alla steg. Det som inte är avgjort ligger kvar, så
ni kan öppna omgången igen och fortsätta.

Rutan **Avslutningen** överst på sidan har stegen i ordning:

1. **Avsluta omgången.** Det är redan gjort om ni klickade på Avsluta spelet. Omgången ligger under Avslutade omgångar på
   startsidan. **Öppna omgången igen** tar er tillbaka till spelet.
2. **Spelarna svarar** på tre frågor på sin egen skärm: vad de ville, vad de trodde om de andra och vad som överraskade.
   Ni ser hur många som har svarat och vilka ni väntar på, men inte vad de skriver. En aktör som ni styr får inga frågor.
3. **Avslöja dolda mål.** Då låses svaren och visas för alla. Saknas något svar får ni en varning, men det går att
   avslöja ändå. Har scenariot inga dolda mål heter knappen **Lås svaren**.
4. **Gå igenom och presentera:**
   - Bedöm varje mål: uppnått, delvis eller inte uppnått.
   - Jämför **Spelarnas svar** med målen. Vem läste de andra rätt?
   - Gå igenom dragen och **Kartans läge** (eventuella taktiska kartritningar ligger kvar där och kan tillfälligt döljas med **Dölj ritningar**). Vilka argument och samordningar höll? Vad hade kunnat förberedas före krisen?
   - Skriv slutsatserna och spara dem, så att de kommer med i presentationen.

**Uteslut** tar bort en aktörs svar ur presentationen. Svaret finns kvar, och ni kan aldrig ändra det en spelare har skrivit.

![Utfall per aktör: lyckade och misslyckade handlingar, det dolda målet och om det uppnåddes](screenshots/aar.png)

### Åtgärder

Klicka på **Gör till åtgärd** vid en insikt eller en godkänd lärdom från AI:n, eller på **Ny åtgärd** för en egen. Skriv vad
som ska göras, vilken prioritet det har och vilken **roll eller funktion** som ansvarar, till exempel Svenska Kraftnät. Skriv
aldrig ett personnamn. Liknar det ett namn varnar formuläret, men det stoppar er inte. E-postadresser och
telefonnummer går inte att spara.

**Ladda ner listan (CSV)** ger en fil som öppnas i Excel.

### Visa och spara

Kryssa i vad som ska med. Varje bild visar sin källa.

| Källa | Innehåll |
|---|---|
| **Speldata** | Spelets logg, slutkartan (med markörer och ritningar), slutsatserna och åtgärderna |
| **Spelarna** | Vad varje aktör ville och vad de trodde om varandra, bredvid de dolda målen. Går att välja när svaren är låsta |
| **AI-analys** | De delar som ni har godkänt, se [AI-analysen](#ai-analysen) |

| Knapp | Ger |
|---|---|
| **Presentera** | Helskärm. Bläddra med piltangenterna, Esc går tillbaka |
| **Spara som PDF** | Webbläsarens utskrift, välj att spara som PDF |
| **Ladda ner PowerPoint** | En fil att ändra i. De hela argumenten står i anteckningarna |
| **Ladda ner Markdown** | Samma innehåll som text |

- **Vändpunkter** är appens urval: handlingar som avgjordes utan tärning, sedan de med störst plus eller minus. Prata om
  ni håller med.
- **Gick mot oddsen** visar handlingar som misslyckades fast chansen var minst 72 %, eller lyckades fast den var högst 42 %.
  Dra inga slutsatser av hur just de gick, där avgjorde slumpen.
- **Metod och begränsningar** säger vad spelet inte visar. Ni kan ändra texten.
- **Personnamn:** skriver någon ett namn i en handling eller ett svar syns det på bilden.

**Säkerhetskopiera och arkivera en omgång:** knappen **Säkerhetskopiera omgång** (finns uppe i efterhandsanalysen,
under **Inställningar** i spelet samt på varje omgångskort på startsidan) laddar ner hela den spelade omgången som en
JSON-fil — alla drag, handlingar, kartritningar, fakta, indikatorer, anteckningar, spelarnas svar, åtgärder och ev. egen
kartbild, men **aldrig** några spelarlänkar eller koder. Filen går att läsa in igen på startsidan med **Återställ
säkerhetskopia**, som skapar en ny omgång med färska länkar.

**Ta bort** på startsidan raderar en omgång för gott. Mallen finns kvar.

# När det behövs

## 7. AI-hjälpen (valfri)

Hela spelet fungerar utan AI. AI:n avgör aldrig något och ser aldrig de dolda målen under spelet.

**Slå på den:** klicka på **AI-inställningar** längst upp på startsidan och klistra in en API-nyckel från
[Claude Console](https://platform.claude.com). Det går bara på datorn som kör appen. Välj sedan modell i spelet, under
**Inställningar**, **AI och kostnad**.

**Stäng av den:** **Ingen AI** döljer knapparna i omgången. Kryssa ur **Tillåt AI i appen** så gäller det alla omgångar. Utan
nyckel är AI:n av.

**Vad den kostar:** bara när ni klickar på en AI-knapp. Priset står bredvid. När månadens tak är nått, 50 kr om ni inte
ändrar det, svarar AI:n inte och spelet fortsätter som vanligt. Se [KOSTNADER.md](KOSTNADER.md).

**Skriv inga känsliga uppgifter.** Texterna skickas till Anthropic, se [SÄKERHET.md](SÄKERHET.md).

| När | Vad AI:n gör | Vad ni gör |
|---|---|---|
| Före spelet | **Föreslå med AI** i Nytt scenario fyller i det som är tomt. **Gör om med AI** ersätter det som finns, och går att ångra | Läs igenom allt, även de dolda målen |
| Före slaget | **Fråga AI-rådgivaren** föreslår hur många argument som är starka, och varför | Bedöm själva. Säger den 0 för och 0 mot hittade den inget starkt argument |
| Efter slaget | **Föreslå text med AI** skriver ett utkast till berättelsen | Ändra och spara |
| Efter spelet | **Skapa AI-analys** skriver en del per aktör, lärdomar och ett förslag till svar | Godkänn, ändra eller stryk varje del |

**Få bättre svar:** under **AI och kostnad** kan ni skriva vad AI:n behöver veta om platsen och resurserna, och vad som är
ett starkt argument i ert scenario. Håll det till en sida, för varje klick betalar för texten. Skriv inga dolda mål där.

**Håller ni med AI:n?** **Hur ofta höll ni med AI:n?** på mallen visar hur ofta ni räknade samma antal starka argument. Det säger
om ni är överens, inte vem som har rätt.

### AI-analysen

Avsluta omgången och avslöja de dolda målen först. Prata helst igenom spelet själva innan ni läser vad AI:n skriver.

<p align="center"><img src="screenshots/ai-analys.png" width="720" alt="AI-analysen som utkast, med hänvisningar till drag och knapparna Godkänn, Ändra och Stryk"></p>

- Varje påstående säger vilket drag det bygger på. Appen tar bort påståenden om drag som inte finns, men kan inte avgöra om
  resten stämmer. Jämför med händelseförloppet.
- Bara godkända delar kommer med i presentationen, med etiketten **AI-analys**.
- Analysen sparas, så ni betalar en gång. **Gör om hela analysen** kostar igen och ersätter alla delar.

## 8. Om något krånglar

### Starta appen

| Det här händer | Gör så här |
|---|---|
| "Windows skyddade datorn" | Klicka **Mer information** och **Kör ändå**. Windows varnar för nedladdade startfiler som det inte känner igen |
| "Python saknas på den här datorn" | Gäller bara om ni startar direkt ur källkoden (inte zip-filen) eller om `python\`-mappen saknas. Packa upp zip-filen på nytt, eller installera Python från python.org |
| "Filerna saknas" | Startfilen kördes inne i zip-filen. Högerklicka på zip-filen och välj **Extrahera alla** |
| "Paketen gick inte att installera" | Gäller bara på Mac eller vid start utan den medföljande `python\`-mappen när datorn saknar internet |
| "Appen får inte skriva i sin mapp" | Flytta mappen till Dokument |
| Webbläsaren öppnas inte | Öppna adressen som står i det svarta fönstret |
| Appen öppnades två gånger | Stäng det ena svarta fönstret. Båda använder samma sparade spel |
| `uvicorn: command not found` | Den virtuella miljön är inte aktiverad i det fönstret. Kör `source .venv/Scripts/activate` i mappen `backend` |
| `Could not import module "main"` | Ni står i fel mapp. Gå till `backend` |
| "Ingen kontakt med backend", eller fel 502 | Det svarta fönstret är stängt. Dubbelklicka på startfilen igen. Utvecklare: starta backend i ett eget fönster |
| Sidan är blank | Ladda om med F5. Hjälper inte det, stäng det svarta fönstret och starta igen |
| Jättestora ikoner eller vita menyer längst ned på sidan | Beror oftast på ett webbläsartillägg (t.ex. läs- eller AI-tillägg i Firefox) som stoppas av appens säkerhetspolicy. Stäng av tillägget för sidan, eller öppna adressen i ett privat/inkognito-fönster |
| Appen frågar efter spelledarkoden igen | Koden har ändrats, eller så är det en annan webbläsare. Koden står i `backend/.env` |

### Spelarlänkarna

| Det här händer | Gör så här |
|---|---|
| "Appen är startad bara för den här datorn" | Stäng det svarta fönstret och dubbelklicka på `starta-med-spelare` |
| Sidan laddar länge och ger upp | Brandväggen stoppar troligen. Öppna Windows-säkerhet, **Brandvägg och nätverksskydd**, **Tillåt en app genom brandväggen** och kryssa i Python för privata nätverk |
| Fortfarande stopp | Kontrollera att wifi-nätet är inställt som **Privat** i Windows |
| Fel adress i länken | Välj en annan adress under **Bjud in spelare** och skanna eller kopiera igen |
| Inget hjälper på ett gäst- eller skolnät | Nätet kan blockera trafik mellan enheter. Dela ett nät från en mobil och anslut alla till det |
| "För många felaktiga koder" | Enheten är spärrad i tio minuter. Det svarta fönstret visar vilken. Bråttom: stäng fönstret och starta appen igen |
| "Länken gäller inte" | Hela länken kom inte med. Kopiera den på nytt |
| "Omgången finns inte längre" | Omgången är borttagen. Starta en ny och skicka nya länkar |

### Bra att veta

- **Säkerhetskopiera en enskild omgång** direkt i gränssnittet med **Säkerhetskopiera omgång** (återställs med
  **Återställ säkerhetskopia** på startsidan). För att säkerhetskopiera *hela* databasen med alla omgångar och egna
  mallar samtidigt: stäng appen och kopiera `backend/wargame.db`.
- **Ny version av appen:** stäng den, packa upp den nya zip-filen och kopiera `backend/wargame.db` och `backend/.env` från den
  gamla mappen till den nya. Spelen och koden följer med.
- **Kör på egen server (Docker/HTTPS):** se [DRIFT.md](DRIFT.md).
- Projektorn går att öppna från en annan dator: `http://<spelledarens adress>:8000/#/scenarios/1/projektor`. Adressen står
  i det svarta fönstret. Siffran är omgångens nummer, samma som i er adressrad.
- Ljudet stängs av under **Inställningar** i spelet, eller uppe till höger på startsidan. Hörs inget: se [Ljudet](#ljudet).
