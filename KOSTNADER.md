# Vad AI:n kostar

En översikt över alla alternativ, så att ni kan välja. Skriven 2026-12-19.

**Det här är uppskattningar.** Priserna per token kommer från
[Anthropics prislista](https://platform.claude.com/docs/en/about-claude/pricing). Hur långa texterna blir
är ett antagande. Några riktiga anrop är uppmätta och står under [kostnad per klick](#ungefärlig-kostnad-per-klick).
Vi räknar med 10 kr per dollar, utan moms.

## Kort svar

- Spelet fungerar helt utan AI och kostar då ingenting.
- Ni betalar bara när spelledaren trycker på en AI-knapp. Inget anrop görs av sig självt.
- Med Sonnet 5.5 kostar en omgång med AI-råd, berättelser och en analys efteråt ungefär 4,72 kr.
- Ett nytt AI-scenario kostar ungefär 72 öre med Sonnet 5.5.

## Alternativ utan kostnad i appen

| Alternativ | Vad ni får | Vad det kräver |
|---|---|---|
| Ingen AI | Hela spelet. Spelledaren bedömer argumenten själv | Inget |
| Kopiera AI-instruktionen | Ett färdigt underlag från en egen AI-tjänst, som ni importerar | Ett konto hos en AI-tjänst och lite handarbete |

Har ni Claude Max, Ultra eller Team ingår
[API-krediter varje månad](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers)
som ni kan hämta ut. Annars köper ni krediter i Claude Console.

## Modellerna

Pris i dollar per miljon tokens. En token är en bit av ett ord. Svaret kostar fem gånger mer än texten
som skickas in, och modellens tänkande räknas som svar.

| Modell | Text in | Svar | Passar för |
|---|---|---|---|
| Fable 5.2 | 8 | 40 | De svåraste uppgifterna. Går inte att välja i appen |
| Opus 5.5 | 4 | 20 | Hög kvalitet. Dubbla priset mot Sonnet |
| Sonnet 5.5 | 2 | 10 | Förvald i appen |
| Haiku 5.5 | 0,10 | 0,50 | Nästan gratis. Fungerade i våra få prov, men med lite sämre språk. Jämför med Sonnet först |

## Ungefärlig kostnad per klick

| | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|---|
| AI-råd om en handling | 80 öre | 40 öre | 20 öre | 1 öre |
| Utkast till berättelse | 56 öre | 28 öre | 14 öre | under 1 öre |
| Nytt scenario, steg 1 och 3 (skissen) | 76 öre | 38 öre | 19 öre | 1 öre |
| Nytt scenario, steg 2 (karta och zoner) | 64 öre | 32 öre | 16 öre | 1 öre |
| Nytt scenario, steg 4 (detaljerna) | 2,12 kr | 1,06 kr | 53 öre | 3 öre |
| Analys efter spelet | 2,56 kr | 1,28 kr | 64 öre | 3 öre |

**Uppmätt 2026-12-19:** ett AI-råd om samma handling i Västerö, ett riktigt anrop per modell. Haiku 0,7 öre,
Sonnet 15 öre (14 öre i grundläge) och Opus 39 öre. Alla tre kom fram till samma antal starka argument.
Ett nytt scenario från ett kort tema kostade 49 öre med Sonnet (11 + 38) och 5 öre med Haiku (1 + 4).
Analysen av ett kort spel med två drag kostade 56 öre med Sonnet och under 1 öre med Haiku. Längre spel kostar mer.

## Hela exempel

En omgång är här 3 drag med 4 aktörer: 12 AI-råd och 12 berättelser, ett klick för varje.

| | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|---|
| Bara AI-råd, en omgång | 9,60 kr | 4,80 kr | 2,40 kr | 12 öre |
| AI-råd och berättelser, en omgång | 16,32 kr | 8,16 kr | 4,08 kr | 20 öre |
| Samma omgång med analys | 18,88 kr | 9,44 kr | 4,72 kr | 24 öre |
| Ett nytt AI-scenario | 2,88 kr | 1,44 kr | 72 öre | 4 öre |
| Allt: nytt scenario, en omgång och analys | 21,76 kr | 10,88 kr | 5,44 kr | 27 öre |
| En månad: 4 omgångar med allt och 2 nya scenarier | 81,28 kr | 40,64 kr | 20,32 kr | 1,02 kr |

**Blandat:** Sonnet till AI-råd och analys, Haiku till berättelser. En omgång kostar då ungefär
3,12 kr.

Frågar ni AI:n igen om samma handling betalar ni en gång till. Fler drag och aktörer ökar kostnaden
i samma takt.

## Högsta kostnad per klick

Varje anrop får ett tak för hur långt svaret får bli, så att ett klick aldrig kan bli oväntat dyrt.
Tabellen visar kostnaden om hela taket används och texten in är så lång som appen räknar med. AI-råd,
berättelse och analys är räknade med Västerös underlag. Svarar en reservmodell, för
att den valda modellens säkerhetsfilter säger nej, kan ett klick med Opus bli något dyrare.

| | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|---|
| AI-råd om en handling | 3,50 kr | 1,75 kr | 87 öre | 4 öre |
| Utkast till berättelse | 2,30 kr | 1,15 kr | 57 öre | 3 öre |
| Nytt scenario, steg 1 och 3 (skissen) | 3,30 kr | 1,65 kr | 83 öre | 4 öre |
| Nytt scenario, steg 2 (karta och zoner) | 3,30 kr | 1,65 kr | 83 öre | 4 öre |
| Nytt scenario, steg 4 (detaljerna) | 8,90 kr | 4,45 kr | 2,23 kr | 11 öre |
| Analys efter spelet | 9,67 kr | 4,83 kr | 2,42 kr | 12 öre |

## Så håller vi nere kostnaden

| Åtgärd | Effekt | Status |
|---|---|---|
| Välja modell i spelledarvyn | Störst. Sonnet halverar kostnaden mot Opus | Klart |
| Visa priset före och efter varje klick | Ni ser vad det kostar | Klart |
| Månadstak i appen | Nya anrop stoppas när taket är nått. 50 kr, ändras i `backend/.env` | Klart |
| Utgiftsgräns i Claude Console | Skydd även om appen räknar fel | Ställs in av er |
| Spara analysen | Ni betalar en gång per omgång, inte varje gång ni läser | Klart |
| Cachat underlag | Några ören per klick med en sidas underlag, när klicken kommer inom fem minuter | Klart |

## Så är det uträknat

| Klick | Tokens in | Tokens i svaret | Tak för svaret |
|---|---|---|---|
| AI-råd om en handling | 4000 | 1200 | 6000 |
| Utkast till berättelse | 4000 | 600 | 3000 |
| Nytt scenario, steg 1 och 3 (skissen) | 2000 | 1500 | 6000 |
| Nytt scenario, steg 2 (karta och zoner) | 2000 | 1200 | 6000 |
| Nytt scenario, steg 4 (detaljerna) | 4000 | 4500 | 20000 |
| Analys efter spelet | 7000 | 5000 | 20000 |

Kostnad = tokens in × priset för text in + tokens i svaret × priset för svar. Exempel, ett AI-råd med
Sonnet: 4 000 × 2 $ + 1 200 × 10 $, delat med en miljon, blir 0,02 dollar eller 20 öre.

Appen sparar den verkliga kostnaden för varje anrop. Efter tre klick med samma modell visar knappen
snittet av era egna anrop i stället för antagandet.
