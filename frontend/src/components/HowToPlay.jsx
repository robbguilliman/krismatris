import { useState } from 'react'

const STEPS = [
  ['Läs läget', 'Spelledaren kan dra ett händelsekort. Det ändrar förutsättningarna i draget.'],
  ['Välj handling', 'Varje aktör skriver vad den gör och varför det borde lyckas.'],
  ['Invänd', 'När alla har sparat säger övriga vad som talar emot. Lägg till det som motargument.'],
  [
    'Avgör',
    'Spelledaren räknar starka argument, +1 för och −1 mot. Två tärningar slås. 7 eller mer lyckas.',
  ],
  ['Berätta och flytta', 'Skriv vad som hände. Flytta markörerna som påverkades och gå till nästa drag.'],
]

// Kort genomgång, så att gruppen kan börja utan regelgenomgång. Öppen när spelet är nytt.
function HowToPlay({ startOpen }) {
  const [open, setOpen] = useState(startOpen)

  return (
    <details
      open={open}
      onToggle={(event) => setOpen(event.currentTarget.open)}
      className="panel px-6 py-4"
    >
      <summary className="cursor-pointer font-mono text-lg font-bold text-accent">
        Så spelar ni
      </summary>
      <ol className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {STEPS.map(([title, text], index) => (
          <li key={title}>
            <h3 className="font-mono font-bold">
              {index + 1}. {title}
            </h3>
            <p className="mt-1 text-sm text-muted">{text}</p>
          </li>
        ))}
      </ol>
      <p className="mt-4 text-sm text-muted">
        Målet är inte att vinna, utan att få svar på analysfrågan. Allt loggas till
        efterhandsanalysen.
      </p>
    </details>
  )
}

export default HowToPlay
