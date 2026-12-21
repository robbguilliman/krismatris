import { useEffect, useState } from 'react'
import { getMapTemplates } from '../api.js'

// Allt som ett underlag kan innehålla. Samma delar, ordning och gränser som i
// public/mallar/underlag.txt och ScenarioPackage i backend. ai: en AI-tjänst kan hjälpa till.
const PARTS = [
  { name: 'Titel', need: 'Måste finnas', write: 'Ett kort namn, högst 120 tecken.' },
  {
    name: 'Aktörer',
    need: 'Måste finnas, 2–6',
    write: 'Namn på varje part. Gärna ett mål som alla ser, ett dolt mål och en färg.',
    ai: 'Mål och dolda mål som krockar',
  },
  {
    name: 'Bakgrund',
    need: 'Bör finnas',
    write: 'Vad har hänt, var, när och vilka berörs? Några stycken text.',
    ai: 'Hela texten',
  },
  {
    name: 'Analysfråga',
    need: 'Bör finnas',
    write: 'Frågan som spelet ska ge svar på. Formulera den helst själva.',
  },
  {
    name: 'Tidsram',
    need: 'Valfritt, högst 300 tecken',
    write: 'Hur lång tid ett drag normalt motsvarar i krisen, t.ex. 6 timmar eller 1 vecka.',
    ai: 'Förslag som passar krisen',
  },
  {
    name: 'Läge',
    need: 'Valfritt, annars full',
    write: 'Grund eller full. Det är bara förvalet, ni kan välja varje gång ni startar.',
  },
  {
    name: 'Förmågekort',
    need: 'Valfritt, högst 4 per aktör',
    write: 'Namn, vem kortet tillhör, när det används, plus 1–3 och hur många gånger.',
    ai: 'Förslag per aktör',
  },
  {
    name: 'Händelsekort',
    need: 'Valfritt, högst 15',
    write: 'Titel, vad som händer, påverkan på slaget (−2 till +2 eller ingen) och vem det gäller.',
    ai: 'Hela kortleken',
  },
  {
    name: 'Indikatorer',
    need: 'Valfritt, högst 3',
    write: 'Namn, beskrivning, startvärde 0–10 och om ett högt värde är bra eller dåligt.',
    ai: 'Förslag, välj själva',
  },
  {
    name: 'Startfakta',
    need: 'Valfritt, högst 6',
    write: 'Det som är sant när spelet börjar, till exempel "Bron är öppen". En per rad.',
    ai: 'Förslag',
  },
  {
    name: 'AI-underlag och AI-kriterier',
    need: 'Valfritt',
    write:
      'Det AI-rådgivaren behöver veta om platsen och resurserna, och vad som är ett starkt argument.',
    ai: 'Båda texterna',
  },
  {
    name: 'Karta',
    need: 'Valfritt, annars väljer ni i granskningen',
    write: 'Vilken karta zonerna ritas på, och platserna som finns där:',
    ai: 'Kartan som passar bäst',
    showMaps: true,
  },
  {
    name: 'Zoner',
    need: 'Valfritt, minst 3. Krävs för karta',
    write: 'Namn, plats på kartan och vad platsen är ett argument för. Högst en zon per plats.',
    ai: 'Namn som passar scenariot',
  },
  {
    name: 'Markörer',
    need: 'Valfritt, högst 20. Kräver karta',
    write: 'Pjäserna på kartan: namn, vem de tillhör, i vilken zon de börjar och om de är dolda.',
    ai: 'Startläget',
  },
]

function ImportChecklist() {
  const [maps, setMaps] = useState([]) // hämtas, så att listan alltid stämmer med backend

  useEffect(() => {
    getMapTemplates()
      .then(setMaps)
      .catch(() => {}) // resten av checklistan går att läsa ändå
  }, [])

  return (
    <ul className="divide-y divide-line border-y border-line">
      {PARTS.map(({ name, need, write, ai, showMaps }) => (
        <li key={name} className="grid gap-x-6 gap-y-1 py-3 md:grid-cols-[11rem_1fr_14rem]">
          <div>
            <p className="font-mono font-bold">{name}</p>
            <p className={`text-sm ${need.startsWith('Måste') ? 'text-accent' : 'text-muted'}`}>
              {need}
            </p>
          </div>
          <div>
            <p>{write}</p>
            {showMaps &&
              maps.map((map) => (
                <p key={map.id} className="text-sm text-muted">
                  <strong className="text-white">{map.name}:</strong>{' '}
                  {map.fixed
                    ? `koordinater, ${map.slots[0].label} till ${map.slots.at(-1).label}, utan zoner`
                    : map.slots.map((place) => place.label).join(', ')}
                </p>
              ))}
          </div>
          {ai && (
            <p className="text-sm text-muted">
              <span className="mr-2 border border-accent px-1.5 font-mono text-xs text-accent">
                AI kan hjälpa
              </span>
              {ai}
            </p>
          )}
        </li>
      ))}
    </ul>
  )
}

export default ImportChecklist
