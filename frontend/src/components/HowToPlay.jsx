import { useState } from 'react'
import Button from './Button.jsx'
import GradeScale from './GradeScale.jsx'
import { FEATURES, modeName } from '../features.js'
import { STEP_NAMES } from './turnPhase.js'

// Texterna har samma ordning som STEP_NAMES. Grundläget ska gå att läsa upp på en minut.
const BASIC_STEP_TEXTS = [
  'Spelledaren läser upp läget.',
  'Alla skriver vad de gör och varför det borde lyckas. Ingen ser de andras. När alla är klara visas de samtidigt.',
  'De andra säger vad som talar emot varje handling.',
  'Starka argument ger +1, starka motargument −1. Två tärningar slås. 7 eller mer lyckas. Spelledaren berättar vad som hände.',
  'Utfallet blir det nya läget. Sedan börjar nästa drag.',
]

const STEP_TEXTS = [
  'Läs upp läget. Dra ett händelsekort om ni vill, det ändrar förutsättningarna i draget.',
  'Varje aktör skriver vad den gör och varför det borde lyckas. De som vill samordna sitt drag (högst en partner) pratar kort ihop sig i rummet och väljer varandra innan de lämnar in. När alla är klara visar du handlingarna samtidigt.',
  'Övriga säger vad som talar emot. Skriv in det som motargument.',
  'Räkna starka argument, +1 för och −1 mot. Två tärningar slås. 7 eller mer lyckas, och slutsumman ger fem nivåer från Bakslag till Klar framgång. Skriv vad som hände och ändra kartan och läget.',
  'Se vad som hände i draget. Utfallet blir det nya läget i nästa drag.',
]

const PLAYER_STEP_TEXTS = [
  'Läs läget. Spelledaren kan dra ett händelsekort som ändrar förutsättningarna i draget.',
  'Skriv vad ni gör, vad ni vill uppnå och varför det borde lyckas. Vill du samordna draget med en annan aktör pratar ni kort ihop er i rummet och väljer varandra under Samordning innan ni lämnar in. Klicka på Lämna in handlingen.',
  'Läs de andras handlingar. Skriv vad som talar emot dem.',
  'Spelledaren räknar starka argument, +1 för och −1 mot. Två tärningar slås. 7 eller mer lyckas, och slutsumman visar hur starkt utfallet blir. Sedan berättar spelledaren vad som hände.',
  'Utfallet blir det nya läget. Spelledaren startar nästa drag.',
]

// Förklaringar som visas när man klickar på namnet. Texten kan skilja sig för spelaren.
// feature är funktionen som förklaras. Är den avslagen i läget visas inte förklaringen.
const TOPICS = [
  {
    name: 'Tärning & utfall',
    feature: 'graded_outcome',
    gradeScale: true,
  },
  {
    name: 'Samordning',
    feature: 'coordination',
    text: 'I steget Handlingar kan två aktörer prata kort ihop sig i rummet och välja varandra under Samordning (högst en partner per drag, ingen avisering skickas). Har båda valt varandra när draget avslöjas får du rutan Godkänn samordning (+1) i avgörandet – bocka i den bara om handlingarna faktiskt drar åt samma håll. Valde bara ena parten uteblir bonusen och glappet syns för alla.',
  },
  {
    name: 'Förmågekort',
    feature: 'capabilities',
    text: 'Det som aktören är särskilt bra på. Klicka på ett kort för att läsa det. När handlingen avgörs väljer ni kort som passar, och de ger plus på slaget. Blixt förbrukas, sköld kan användas flera gånger.',
  },
  {
    name: 'Fakta',
    feature: 'facts',
    text: 'Lyckade handlingar blir fakta. Använd dem i era argument och välj dem under Stöds av fakta. Bedömer spelledaren före slaget att argumentet är starkt ger det +1. Faktumet ger inget plus av sig självt.',
  },
  {
    name: 'Indikatorer',
    feature: 'indicators',
    text: 'Visar hur läget utvecklas, från 0 till 10. Spelledaren justerar dem efter ett avgörande. De ändrar inte slaget direkt, men när en indikator når Bra eller Dåligt föreslår appen ett faktum. Det kan alla bygga argument på, för eller emot. Efterhandsanalysen visar utvecklingen i ett diagram.',
  },
  {
    name: 'Två skärmar',
    text: 'Visa projektorn öppnar det gemensamma läget i ett eget fönster. Dra det till projektorn och behåll den här vyn för dig själv. Projektorn visar inte dolda mål förrän de avslöjas i efterhandsanalysen, och handlingarna syns först när du visar dem för alla.',
  },
  {
    name: 'Dolda markörer',
    feature: 'hidden_tokens',
    text: 'En obekräftad markör har streckad ram. Den syns bara för dig och aktören som äger den, inte på projektorn. Klicka på markören och välj Bekräfta position när de andra har upptäckt den.',
  },
  {
    name: 'Egna tärningar',
    text: 'Välj Egna tärningar vid avgörandet om ni vill slå på bordet. Klicka på Visa siffran: den räknar in argument, kort och din justering, och syns för alla. Slå två tärningar och skriv in summan. Med Digitala tärningar slår appen.',
  },
  {
    name: 'Gå förbi regler',
    text: 'Appen stoppar aldrig dig som spelledare. Säger en regel nej kan du välja Gör ändå och skriva varför. Vid avgörandet kan du justera summan eller bestämma utfallet utan tärning. Alla ingrepp och motiveringar syns i efterhandsanalysen.',
  },
  {
    name: 'Ingrip',
    text: 'Händer något som scenariot inte räknade med? Öppna Ingrip och lägg till en händelse, en markör, en aktör som du själv styr eller berätta vad som händer. Skriv varför. Allt syns i efterhandsanalysen och försvinner om ni nollställer.',
  },
  {
    name: 'Insikter',
    feature: 'insights',
    text: 'Markera insikt sparar en lärdom, risk eller fråga medan ni spelar. De samlas i efterhandsanalysen, där de kan bli åtgärder.',
  },
  {
    name: 'Efter spelet',
    text: 'Klicka på Avsluta spelet i steget Klart. Då får spelarna tre frågor på sin skärm. Avslöja målen när alla har svarat. Gör sedan lärdomarna till åtgärder och visa presentationen.',
  },
]

const PLAYER_TOPICS = [
  {
    name: 'Tärning & utfall',
    feature: 'graded_outcome',
    gradeScale: true,
  },
  {
    name: 'Samordning',
    feature: 'coordination',
    text: 'Vill du samordna ditt drag med en annan aktör pratar ni först kort ihop er i rummet under steget Handlingar. Sedan väljer båda varandra under Samordning innan ni lämnar in (högst en aktör per drag – appen skickar ingen avisering). Väljer ni varandra kan spelledaren godkänna +1 på slaget om handlingarna drar åt samma håll. Väljer den andra parten inte dig tillbaka uteblir +1 och glappet syns när draget avslöjas.',
  },
  {
    name: 'Förmågekort',
    feature: 'capabilities',
    text: 'Det som din aktör är särskilt bra på. Klicka på ett kort för att läsa det. Önska kort som passar när du skriver din handling. Spelledaren avgör vilka som gäller, och de ger plus på slaget. Blixt förbrukas, sköld kan användas flera gånger.',
  },
  {
    name: 'Fakta',
    feature: 'facts',
    text: 'Det som är sant just nu, under Läget. Använd det i Argument för och välj det under Stöds av fakta. Bedömer spelledaren att argumentet är starkt ger det +1. Faktumet ger inget plus av sig självt.',
  },
  {
    name: 'Indikatorer',
    feature: 'indicators',
    text: 'Visar hur läget utvecklas, från 0 till 10. Spelledaren justerar dem. De ändrar inte slaget direkt, men du kan använda dem i dina argument.',
  },
  {
    name: 'Dolt mål',
    text: 'Bara du och spelledaren ser ditt dolda mål. Det avslöjas i efterhandsanalysen, där ni bedömer om det uppnåddes.',
  },
  {
    name: 'Dolda markörer',
    feature: 'hidden_tokens',
    text: 'Dina markörer på kartan har vit ram. Är ramen streckad ser bara du och spelledaren markören, tills spelledaren bekräftar positionen.',
  },
  {
    name: 'Efter spelet',
    text: 'När spelledaren avslutar omgången får du tre frågor: vad ni ville, vad ni trodde om de andra och vad som överraskade er. Svaren visas för alla när målen avslöjas.',
  },
]

// På en smal skärm skulle den öppna rutan skymma det som ska göras.
const isWide = () => window.matchMedia('(min-width: 64rem)').matches

// Kort genomgång, så att gruppen kan börja utan regelgenomgång. Öppen när spelet är nytt.
// forPlayer ger texterna för spelarvyn. inDialog är true i spelledarens ruta, där allt är öppet. mode är omgångens läge, se features.js.
function HowToPlay({ startOpen, mode, forPlayer = false, inDialog = false }) {
  const [open, setOpen] = useState(() => inDialog || (startOpen && isWide()))
  const [topic, setTopic] = useState(null) // namnet på den öppna förklaringen
  const stepTexts = {
    grund: BASIC_STEP_TEXTS,
    full: forPlayer ? PLAYER_STEP_TEXTS : STEP_TEXTS,
  }[mode]
  const topics = (forPlayer ? PLAYER_TOPICS : TOPICS).filter(
    ({ feature }) => !feature || FEATURES[feature].includes(mode),
  )
  const shownTopic = topics.find(({ name }) => name === topic)

  return (
    <details
      open={open}
      onToggle={(event) => setOpen(event.currentTarget.open)}
      className="panel px-4 py-2.5"
    >
      <summary className="flex cursor-pointer items-center justify-between gap-2 font-mono text-sm font-bold tracking-wider text-accent uppercase">
        <span>Så spelar ni: {modeName(mode).toLowerCase()}</span>
        <span className="text-xs font-normal text-muted" aria-hidden="true">
          {open ? 'Dölj ▴' : 'Visa ▾'}
        </span>
      </summary>
      <ol className="mt-4 grid grid-cols-[repeat(auto-fit,minmax(min(13rem,100%),1fr))] gap-4 border-t border-line pt-4">
        {STEP_NAMES.map((name, index) => (
          <li key={name}>
            <h3 className="font-mono font-bold">
              {index + 1}. {name}
            </h3>
            <p className="mt-1 text-sm text-muted">{stepTexts[index]}</p>
          </li>
        ))}
      </ol>
      <div className="mt-4 flex flex-wrap gap-2">
        {topics.map(({ name }) => (
          <Button
            key={name}
            secondary
            type="button"
            aria-expanded={topic === name}
            onClick={() => setTopic(topic === name ? null : name)}
          >
            {name} {topic === name ? '▴' : '▾'}
          </Button>
        ))}
      </div>
      {shownTopic && (
        <div className="mt-2 max-w-4xl border-l-2 border-accent pl-3 text-sm">
          {shownTopic.gradeScale ? <GradeScale forPlayer={forPlayer} /> : <p>{shownTopic.text}</p>}
        </div>
      )}
      <p className="mt-4 text-sm text-muted">
        Målet är inte att vinna, utan att få svar på analysfrågan. Allt loggas till
        efterhandsanalysen.
      </p>
    </details>
  )
}

export default HowToPlay
