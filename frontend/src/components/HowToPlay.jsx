import { useState } from 'react'
import Button from './Button.jsx'
import { STEP_NAMES } from './turnPhase.js'

// En text per steg, i samma ordning som STEP_NAMES.
const STEP_TEXTS = [
  'Spelledaren kan dra ett händelsekort. Det ändrar förutsättningarna i draget.',
  'Varje aktör skriver vad den gör och varför det borde lyckas.',
  'När alla har lämnat in visar spelledaren handlingarna för alla samtidigt.',
  'Övriga säger vad som talar emot. Skriv in det som motargument.',
  'Spelledaren räknar starka argument, +1 för och −1 mot. Två tärningar slås. 7 eller mer lyckas.',
  'Skriv vad som hände. Flytta markörerna och justera indikatorerna som påverkades.',
  'Gå vidare när alla är klara. Utfallet blir det nya läget.',
]

// Samma steg, skrivna till spelaren.
const PLAYER_STEP_TEXTS = [
  'Läs läget. Spelledaren kan dra ett händelsekort som ändrar förutsättningarna i draget.',
  'Skriv vad ni gör, vad ni vill uppnå och varför det borde lyckas. Klicka sedan på Lämna in handlingen.',
  'När alla har lämnat in visar spelledaren handlingarna för alla samtidigt.',
  'Läs de andras handlingar. Skriv vad som talar emot dem.',
  'Spelledaren räknar starka argument, +1 för och −1 mot. Två tärningar slås. 7 eller mer lyckas.',
  'Spelledaren berättar vad som hände, flyttar markörer och justerar indikatorer.',
  'Spelledaren går vidare när alla är klara. Utfallet blir det nya läget.',
]

// Förklaringar som visas när man klickar på namnet. Texten kan skilja sig för spelaren.
const TOPICS = [
  {
    name: 'Förmågekort',
    text: 'Det som aktören är särskilt bra på. Klicka på ett kort för att läsa det. När handlingen avgörs väljer ni kort som passar, och de ger plus på slaget. Blixt förbrukas, sköld kan användas flera gånger.',
  },
  {
    name: 'Fakta',
    text: 'Lyckade handlingar blir fakta. Använd dem i era argument och välj dem under Stöds av fakta. Bedömer spelledaren före slaget att argumentet är starkt ger det +1. Faktumet ger inget plus av sig självt.',
  },
  {
    name: 'Indikatorer',
    text: 'Visar hur läget utvecklas, från 0 till 10. Spelledaren justerar dem efter ett avgörande. De ändrar inte slaget direkt, men när en indikator når Bra eller Dåligt föreslår appen ett faktum. Det kan alla bygga argument på, för eller emot. Efterhandsanalysen visar utvecklingen i ett diagram.',
  },
  {
    name: 'Två skärmar',
    text: 'Öppna projektorvy visar det gemensamma läget i ett eget fönster. Dra det till projektorn och behåll den här vyn för dig själv. Projektorn visar inte dolda mål förrän de avslöjas i efterhandsanalysen, och handlingarna syns först när du avslöjar dem.',
  },
  {
    name: 'Dolda markörer',
    text: 'En obekräftad markör har streckad ram. Den syns bara för dig och aktören som äger den, inte på projektorn. Klicka på markören och välj Bekräfta position när de andra har upptäckt den.',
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
    text: 'Markera insikt sparar en lärdom, risk eller fråga medan ni spelar. De samlas överst i efterhandsanalysen.',
  },
]

const PLAYER_TOPICS = [
  {
    name: 'Förmågekort',
    text: 'Det som din aktör är särskilt bra på. Klicka på ett kort för att läsa det. Önska kort som passar när du skriver din handling. Spelledaren avgör vilka som gäller, och de ger plus på slaget. Blixt förbrukas, sköld kan användas flera gånger.',
  },
  {
    name: 'Fakta',
    text: 'Det som är sant just nu, under Läget. Använd det i Argument för och välj det under Stöds av fakta. Bedömer spelledaren att argumentet är starkt ger det +1. Faktumet ger inget plus av sig självt.',
  },
  {
    name: 'Indikatorer',
    text: 'Visar hur läget utvecklas, från 0 till 10. Spelledaren justerar dem. De ändrar inte slaget direkt, men du kan använda dem i dina argument.',
  },
  {
    name: 'Dolt mål',
    text: 'Bara du och spelledaren ser ditt dolda mål. Det avslöjas i efterhandsanalysen, där ni bedömer om det uppnåddes.',
  },
  {
    name: 'Dolda markörer',
    text: 'Dina markörer på kartan har vit ram. Är ramen streckad ser bara du och spelledaren markören, tills spelledaren bekräftar positionen.',
  },
]

// Kort genomgång, så att gruppen kan börja utan regelgenomgång. Öppen när spelet är nytt.
// forPlayer ger texterna för spelarvyn.
function HowToPlay({ startOpen, forPlayer = false }) {
  const [open, setOpen] = useState(startOpen)
  const [topic, setTopic] = useState(null) // namnet på den öppna förklaringen
  const stepTexts = forPlayer ? PLAYER_STEP_TEXTS : STEP_TEXTS
  const topics = forPlayer ? PLAYER_TOPICS : TOPICS

  return (
    <details
      open={open}
      onToggle={(event) => setOpen(event.currentTarget.open)}
      className="panel px-6 py-4"
    >
      <summary className="cursor-pointer font-mono text-lg font-bold text-accent">
        Så spelar ni
      </summary>
      <ol className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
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
      {topic && (
        <p className="mt-2 max-w-4xl border-l-2 border-accent pl-3 text-sm">
          {topics.find(({ name }) => name === topic).text}
        </p>
      )}
      <p className="mt-4 text-sm text-muted">
        Målet är inte att vinna, utan att få svar på analysfrågan. Allt loggas till
        efterhandsanalysen.
      </p>
    </details>
  )
}

export default HowToPlay
