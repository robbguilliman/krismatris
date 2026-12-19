# Krigsspelsledaren

En webbapp för att leda ett **analytiskt matrisspel** (seminariekrigsspel). En grupp spelar
olika parter i en kris, argumenterar för sina handlingar och får svar på en analysfråga.
Appen håller ordning på dragen och sammanställer en efterhandsanalys.

Byggd under en endags-hackathon.

![Startsidan: kort om spelet, stegen i ett drag och mallarna](screenshots/startsida.png)

## Så fungerar det

Ett drag har sju steg. En stegrad i spelet visar var gruppen är och vad som ska göras nu.

1. **Läget och kort:** läs läget. Spelledaren kan dra ett händelsekort som ändrar det.
2. **Handlingar:** alla aktörer lägger sina handlingar innan något avgörs.
3. **Avslöja:** när alla har lämnat in visar spelledaren handlingarna för alla samtidigt.
4. **Motargument:** övriga aktörer säger vad som talar emot.
5. **Avgörande:** spelledaren bedömer argumenten och två tärningar slås. **7 eller mer lyckas.**
6. **Berättelse och karta:** spelledaren skriver vad som hände och flyttar markörerna som
   påverkades.
7. **Nästa drag:** utfallet blir det nya läget.

Överst i spelet ligger **Så spelar ni**, en kort genomgång av stegen. Spelledaren och spelarna har
varsin version. Därunder har analysfrågan, stegen, indikatorerna, läget och händelsekorten egna
rutor.

![Spelledarvyn överst: analysfrågan, steg i draget, indikatorer, läget och händelsekort](screenshots/spelledarvy.png)

Längre ned ligger kartan och aktörernas handlingar. Stegraden följer med när ni rullar.

![Spelledarvyn längre ned: stegraden, karta med radar till vänster och aktörernas handlingar till höger](screenshots/spelvy.png)

### Avgörandet

Starka argument för ger +1 och starka motargument −1. Händelsekort och **förmågekort** kan också
ändra summan, som stannar mellan −3 och +3. Uträkningen visas innan ni slår.

Varje aktör har egna förmågekort för det den är särskilt bra på. Kort med blixt förbrukas, kort
med sköld går att använda flera gånger. Spelledaren bedömer om kortet passar handlingen.

<img src="screenshots/avgorande.png" width="332" alt="Formuläret för avgörande: antal starka argument, valbara förmågekort och uträkningen före slaget">

### Spelledarens frihet

Appen stoppar aldrig spelledaren. Säger en regel nej visas **Gör ändå**, som frågar efter en
motivering. Spelledaren kan också justera summan, avgöra utan tärning, återöppna ett avgörande och
ge tillbaka ett förmågekort. Med **Ingrip** lägger spelledaren till en händelse, en markör eller en aktör mitt i spelet. Varje ingrepp visas med sin motivering i efterhandsanalysen.

![Spelledarens ingrepp i efterhandsanalysen: en justering med motivering](screenshots/ingrepp.png)

### Läget: fakta, indikatorer och insikter

- **Fakta:** en lyckad handling kan bli ett faktum, till exempel "Hamnen har ström". Alla kan sedan
  bygga argument på det.
- **Indikatorer:** två eller tre mätare visar hur läget utvecklas. När en mätare når Bra eller
  Dåligt föreslår appen ett faktum.
- **Insikter:** lärdomar, risker och frågor sparas medan ni spelar.

### Två vyer på samma dator

Spelledaren har sin egen vy med alla verktyg. **Öppna projektorvy** visar det gemensamma läget i
ett eget fönster, med stor text och utan knappar.

1. Anslut projektorn och utöka skrivbordet (Windows + P, "Utöka"). Spegla inte skärmen.
2. Klicka **Öppna projektorvy** och dra fönstret till projektorn. F11 ger helskärm.
3. Spela i spelledarvyn. Projektorn uppdateras inom några sekunder.

Det gör **dolda mål** möjliga: servern skickar dem inte till projektorvyn förrän spelledaren
avslöjar dem i efterhandsanalysen.

Samma sak gäller **dolda markörer** på kartan. En obekräftad markör syns bara för spelledaren och
aktören som äger den, tills spelledaren bekräftar positionen.

### Roller

| Roll | Kommer in med | Får göra |
|---|---|---|
| Spelledare | spelledarkoden | allt |
| Spelare | sin egen länk | se det gemensamma läget, sitt eget dolda mål, sina egna kort och handlingar, lägga handlingar för sin egen aktör och skriva motargument mot de andras |
| Publik | ingen kod | se startsidan och projektorvyn |

Servern avgör rollen i varje anrop. Koderna är till för att ingen ska råka öppna fel vy. Trafiken
är inte krypterad, så använd ett nätverk ni litar på.

Så gör ni: [Spelledarkoden](#spelledarkoden-steg-för-steg) och
[Anslut andra datorer och mobiler](#anslut-andra-datorer-och-mobiler-steg-för-steg).

![Projektorvyn: stegraden, läget, kartan, indikatorerna och aktörernas handlingar med stor text](screenshots/projektor.png)

### Spelarvyn

Varje spelare kan ha sin egen skärm, öppnad med spelarlänken. Där lämnar spelaren in sin handling,
följer den från Inlämnad till utfallet, ser sitt dolda mål och sina förmågekort, och skriver
motargument när spelledaren har avslöjat handlingarna. Spelledaren ser allt inom några sekunder och
avgör som vanligt. Spelarvyn är valfri: spelledaren kan också skriva in handlingar åt en aktör.

![Spelarvyn: analysfrågan och stegen överst, den egna handlingen med utfall, de andras handlingar, det dolda målet, förmågekorten, läget, indikatorerna och kartan](screenshots/spelare.png)

### Efterhandsanalysen

När spelet är slut visar efterhandsanalysen (AAR) insikter, alla drag, utfall, använda kort och
förflyttningar, samt spelledarens ingrepp. Ett diagram visar hur indikatorerna ändrades, med en motivering till varje ändring.
Där avslöjar och bedömer ni också de dolda målen och skriver era slutsatser. Är omgången avslutad kan en valfri AI skriva en analys, och ni
godkänner varje del innan den kommer med i presentationen. Analysen går att visa som bilder i helskärm, och att spara som PDF, PowerPoint eller Markdown.

![Efterhandsanalysen: utfall per aktör och händelseförlopp med använda förmågekort](screenshots/aar.png)

Läs mer om vad varje funktion gör, och varför, i [SPELGUIDE.md](SPELGUIDE.md).

**Principen: människor bedömer.** Appen räknar, slår tärningar och loggar. Den avgör inte
vad som är ett bra argument. En valfri AI-rådgivare kan föreslå vilka argument som är
starka och skriva utkast till berättelsen, men spelledaren bestämmer.

## Kom igång

Du behöver Python, Node.js och Git. Appen är utvecklad med Python 3.14 och Node 22.
Kommandona är för Git Bash i Windows. På Mac och Linux skriver du
`source .venv/bin/activate` i stället.

**Hämta koden:**

```bash
git clone https://github.com/robbguilliman/krismatris.git
cd krismatris
```

**Terminal 1, backend:**

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Terminal 2, frontend:**

```bash
cd frontend
npm install
npm run dev -- --host
```

Öppna <http://localhost:5173> och klicka **Spela exemplet: Stormen över Västerö**. Appen frågar efter
spelledarkoden, se nästa avsnitt.

### Spelledarkoden, steg för steg

Koden är spelledarens lösenord. Bara den som har den kan styra spelet och se de dolda målen.

1. Skapa filen `backend/.env` från mallen. `-n` gör att en fil som redan finns inte skrivs över.

   ```bash
   cp -n backend/.env.example backend/.env
   ```

2. Öppna `backend/.env` i en textredigerare och skriv en egen kod. Använd a-z, siffror och
   bindestreck.

   ```text
   GM_CODE=valfri-egen-kod
   ```

3. Spara. Koden gäller direkt, utan omstart.
4. Öppna <http://localhost:5173> och starta en omgång. Skriv koden i rutan **Ange spelledarkod**.
   Webbläsaren kommer ihåg den.

- **Utan egen kod:** backend skapar en vid varje start. Den står efter `Spelledarkod:` i
  terminalen där backend körs.
- **Glömt koden:** titta i `backend/.env`.
- **Byta kod:** ändra raden och spara. Alla webbläsare som använde den gamla koden frågar igen.
- **Dela inte filen.** Git ignorerar `.env`, så den följer inte med till GitHub.

### Anslut andra datorer och mobiler, steg för steg

Bara spelledarens dator kör appen. De andra behöver en webbläsare och samma nätverk.

1. Anslut alla enheter till samma wifi.
2. Starta backend som vanligt, och frontend **med `--host`**. Utan `--host` svarar appen bara på
   spelledarens egen dator.

   ```bash
   npm run dev -- --host
   ```

3. Frågar Windows om Node.js får använda nätverket, välj **Tillåt** för privata nätverk.
4. Öppna spelet på <http://localhost:5173>, skriv spelledarkoden och öppna **Bjud in spelare**.
5. Klicka **Kopiera länk** vid en aktör och skicka länken till den spelaren, till exempel i en
   chatt. Den ser ut så här: `http://192.168.1.20:5173/#/spela/...`
6. Spelaren öppnar länken och ser "Du spelar", sin aktör och formuläret för handlingen. Spelaren
   behöver ingen spelledarkod.

Prova en länk på en mobil innan gruppen kommer. Datorns adress kan ändras när den byter nätverk,
så kopiera länkarna på nytt på plats.

**Om länken inte öppnas:**

| Det här händer | Gör så här |
|---|---|
| Sidan laddar länge och ger upp | Brandväggen stoppar troligen. Öppna Windows-säkerhet, **Brandvägg och nätverksskydd**, **Tillåt en app genom brandväggen** och kryssa i Node.js för privata nätverk. |
| Fortfarande stopp | Kontrollera att wifi-nätet är inställt som **Privat** i Windows nätverksinställningar. |
| Fel adress i länken | Står det flera adresser under **Bjud in spelare**, välj en annan och kopiera igen. |
| Inget hjälper på ett gäst- eller skolnät | Nätet kan blockera trafik mellan enheter. Dela ett nät från en mobil eller från datorn och anslut alla till det. |
| "Länken gäller inte" | Hela länken kom inte med. Kopiera den på nytt. |
| "Ingen kontakt med backend" | Starta backend på spelledarens dator. |
| "Omgången finns inte längre" | Omgången är borttagen. Starta en ny från en mall och skicka nya länkar. |

**Projektorn** behöver ingen egen dator. Vill ni ändå köra den från en annan dator öppnar ni
`http://<spelledarens adress>:5173/#/scenarios/1/projektor`. Siffran 1 är omgångens nummer, samma
som i spelledarens adressfält. Den vyn kräver ingen kod.

### AI-rådgivaren (valfritt)

Allt utom rådgivaren fungerar utan nyckel. För att använda den behöver du en API-nyckel från
[Claude Console](https://platform.claude.com). Klistra in den efter `ANTHROPIC_API_KEY=` i
`backend/.env`. När du frågar AI:n skickas texterna om scenariot och handlingen till Anthropic,
så skriv inte in känsliga uppgifter.

**Det kostar pengar, men bara när spelledaren klickar på en AI-knapp.** Priset står vid varje knapp.
I rutan **AI och kostnad** i spelledarvyn väljer ni modell (Haiku, Sonnet eller Opus) eller Ingen AI,
och ser vad omgången och månaden har kostat. När månadstaket är nått svarar AI:n inte längre. Taket är
50 kr och ändras med `AI_MONTHLY_BUDGET=` i `backend/.env`. Appens siffror är ungefärliga, så sätt
gärna också en utgiftsgräns i Claude Console. Alla alternativ står i [KOSTNADER.md](KOSTNADER.md).

## Tester

```bash
cd backend
source .venv/Scripts/activate
pytest
```

## Mallar och omgångar

Startsidan visar **mallar** och **omgångar**. En mall är ett orört scenario. När ni startar den
gör appen en egen kopia med nya spelarlänkar, så samma mall går att spela hur många gånger som helst.
"Stormen över Västerö" är en inbyggd mall och finns alltid. Där finns också fyra korta exempel, ett
för varje annan karta: kust, stad, gräns och rutnät.

Varje mall har två knappar. Förvalet är markerat:

- **Spela grundläge:** handlingar, motargument, tärning, dolda mål och karta. Går att förklara på en
  minut. Förvalt för Stormen över Västerö.
- **Spela fullt läge:** dessutom händelsekort, förmågekort, fakta, indikatorer och insikter.

Reglerna är desamma. Ni kan byta från grundläge till fullt läge mitt i spelet, men inte tillbaka.

När spelet är klart klickar ni **Avsluta omgång** i efterhandsanalysen. Omgången flyttas då till
**Avslutade omgångar** och går att öppna igen. **Ta bort** på startsidan raderar en omgång för gott.

Har ni en egen karta i rummet kryssar ni i **Vi har en egen karta** på mallen innan ni startar. Då
visas ingen karta i appen, men allt annat fungerar som vanligt.

En omgång är ett helt spel med flera drag. "Omgång 2" är det andra spelet på samma mall.

## Egna scenarier

Det finns två sätt:

| | Nytt scenario | Importera scenario |
|---|---|---|
| Så gör ni | fyller i fyra steg i appen | skriver ett underlag som vanlig text |
| Passar när | ni vill börja spela snabbt | ni vill ha med allt, eller någon annan skriver scenariot |
| Händelsekort | med AI-hjälpen | ja |
| Resultat | ett spel som startar direkt, eller en mall med AI-hjälpen | en mall att starta omgångar från |

### Nytt scenario

1. **Scenario:** titel, bakgrund och analysfråga.
2. **Karta:** välj en av sju kartor, eller ingen om ni har en egen i rummet. På de kartor som har zoner
   namnger ni dem själva.
3. **Aktörer:** två till fyra, med mål, dolt mål, färg och förmågekort.
4. **Granska och starta:** kontrollera allt och välj grundläge eller fullt läge. Inget sparas förrän ni startar, och sedan är aktörerna
   låsta.

![Nytt scenario, steg 2: sju kartor att välja mellan, eller ingen karta](screenshots/nytt-scenario.png)

**AI-hjälpen (valfri, kräver API-nyckel).** Skriv ett tema eller fyll i det ni vet, så fyller **Fyll i
resten** i det som är tomt. **Skapa detaljerna** i det sista steget gör händelsekort, förmågekort,
indikatorer, startfakta, zoner, markörer och underlag till AI-rådgivaren. Ni granskar allt innan det
sparas som en mall. Det ni själva har skrivit ändras aldrig. Priset står vid knapparna, se
[KOSTNADER.md](KOSTNADER.md).

### Importera scenario

Klicka **Importera scenario** på startsidan, så visas en checklista över allt som kan finnas med. Där
finns också:

- **Underlaget:** en textfil med alla rubriker, att fylla i. Den som beställer spelet kan göra det
  utan teknisk kunskap. Se [underlaget](frontend/public/mallar/underlag.txt) och
  [ett ifyllt exempel](frontend/public/mallar/exempel.txt).
- **AI-instruktionen (valfritt):** en text att klistra in i en AI-tjänst, som fyller i underlaget
  åt er utan API-nyckel. Appen skickar inget själv. Läs igenom svaret innan ni importerar det.

Klistra in det ifyllda underlaget eller välj filen, och tryck på **Granska underlaget**. Ni ser hur
appen har tolkat det: aktörer, kort, karta och markörer. Där går det också att byta karta. Säger
underlaget inte vilken karta det ska vara frågar appen. Inget sparas förrän ni trycker på **Spara som
mall**. Är något fel visas vad som ska rättas. **Ladda ner som text** sparar resultatet som ett underlag att
ändra i och importera igen.

Dolda markörer syns i granskningen, så visa den inte på projektorn.

![Granskningen före import: kartan med zoner och markörer, aktörerna och antalet kort](screenshots/granskning.png)

### Exportera scenario

**Exportera scenario** i spelledarvyn sparar ett scenarios startläge som en fil (JSON), som går att
importera igen. Det som har spelats följer inte med. Både underlaget och filen kan innehålla dolda
mål, så dela dem inte med spelarna.

### Vad ett scenario kan innehålla

| Del | Antal |
|---|---|
| Aktörer | 2–4, med högst 4 förmågekort var |
| Karta | ö, kust, stad, gräns, rutnät, tomt rutnät eller tomt hexagonnät (A1–H6, utan zoner) |
| Zoner | 3–5 på ö och kust, 3–6 på de andra. Inga alls om scenariot saknar karta |
| Händelsekort | högst 15 |
| Indikatorer | högst 3 |
| Startfakta | högst 6 |
| Markörer | högst 20 |

## Teknik

| Del | Teknik |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI (Python) |
| Databas | SQLite |
| AI-rådgivare | Claude via Anthropics Python-bibliotek |

```text
backend/
  main.py         startar appen
  routers/        API-adresserna, en fil per område
  models.py       vad API:et tar emot och skickar
  queries.py      läser ur databasen och filtrerar efter roll
  rules.py        regler som kan säga nej, och spelledarens ingrepp
  game_logic.py   spelreglerna, utan databas
  features.py     vilka funktioner som visas i grundläge och fullt läge
  zones.py        kartmallarna och zonerna
  package_map.py  granskning före import, och byte av karta
  packages.py     importerar och exporterar scenarier
  templates.py    mallar, och att starta en omgång från en mall
  package_text.py läser och skriver underlag som vanlig text
  scenarios/      färdiga scenarier som JSON, till exempel vastero.json
  ai_advisor.py   AI-rådgivaren: texterna och anropet till Claude
  ai_cost.py      modellerna, priserna och månadstaket
  scenario_ai.py  AI-hjälpen i Nytt scenario
  analysis_ai.py  AI-analysen efter spelet
  deck.py         efterhandsanalysen som bilder
  deck_export.py  bilderna som PowerPoint och Markdown
  ai_log.py       sparar kostnader och AI:ns bedömningar, och räknar hur ofta ni håller med
  roles.py        spelledare, spelare och publik
  settings.py     läser backend/.env
  db.py           databasen, migrering och nollställning
  tests/          pytest
frontend/src/
  pages/          startsida, Nytt scenario, spelvy, projektorvy, spelarvy och efterhandsanalys
  components/     karta, stegrad, kort, tärningar med mera
  api.js          alla anrop till backend
```

Hur delarna hänger ihop, och reglerna som inte får brytas, står i [ARKITEKTUR.md](ARKITEKTUR.md).

API:ets dokumentation finns på <http://localhost:8000/docs> när backend är igång.

## Begränsningar

- En spelledare styr spelet från en dator. Spelarna kan bara lämna in handlingar och motargument,
  och projektorvyn går bara att titta på.
- En spelare lägger en handling per drag. Spelledaren kan lägga till fler.
- **Nytt scenario** utan AI-hjälpen har inga händelsekort, se **Egna scenarier**.
  Kartan och aktörerna väljs innan spelet startar och går inte att ändra efteråt.
- Det finns sju kartor. Platserna på dem är fasta, men zonernas namn väljer ni själva.
- Ett avgörande kan bara återöppnas i samma drag. Utfall i avslutade drag är låsta, men det går
  att nollställa hela scenariot.
- Spelet sparas i `backend/wargame.db`. En äldre databas uppdateras oftast av sig själv när
  backend startas. Vill ni spela exemplet från början startar ni en ny omgång på
  startsidan.
