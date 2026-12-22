import { createContext, useContext } from 'react'

// Vilka funktioner som är på i varje läge. Reglerna är desamma, grundläget visar bara mindre.
// Flytta en funktion genom att ändra listan här och på samma sätt i backend/features.py. Ett test
// jämför listorna. Handlingar, avslöjande, motargument, tärning, berättelse, dolda mål och karta
// finns alltid.
export const FEATURES = {
  desired_result: ['full'], // fältet Önskat resultat på handlingen
  graded_outcome: ['full'], // agy: fem nivåer på tärningsslaget i fullt läge
  coordination: ['full'], // agy: samordnade handlingar (+1 vid godkänd ömsesidig samordning)
  capabilities: ['full'], // förmågekort
  facts: ['full'], // Läget: fakta och stödjande fakta
  indicators: ['full'],
  insights: ['full'],
  event_deck: ['full'], // händelsekorten
  hidden_tokens: ['full'], // ägaren ser sina obekräftade markörer
  radar: ['full'], // radarn på kartan och "Nära"
  reflections: ['grund', 'full'], // spelarnas svar efter spelet
  action_items: ['grund', 'full'], // åtgärdslistan
  odds: ['grund', 'full'], // bilden Gick mot oddsen
  turn_steps: ['full'], // stegraden. Utan den visas en enda rad om draget
  public_timeline: ['grund', 'full'], // tidslinjen på projektorn och hos spelarna
}

// Lägena i den ordning de visas, med det som skiljer dem åt.
export const MODES = [
  {
    id: 'grund',
    name: 'Grundläge',
    playLabel: 'Spela grundläge',
    text: 'Handlingar, motargument, tärning, dolda mål och karta. Går att förklara på en minut.',
  },
  {
    id: 'full',
    name: 'Fullt läge',
    playLabel: 'Spela fullt läge',
    text: 'Grundläget och dessutom graderat utfall, samordning, händelsekort, förmågekort, fakta, indikatorer och insikter.',
  },
]

export const modeName = (mode) => MODES.find(({ id }) => id === mode).name

// Om en funktion är på i omgången.
export const isOn = (scenario, feature) => FEATURES[feature].includes(scenario.mode)

// Bara åt ett håll. Nollställningen går tillbaka till läget som omgången startades i.
export const canSwitchToFull = (scenario) => scenario.mode !== 'full'

// Sidan anger omgångens läge en gång, och komponenterna under den frågar med useFeature eller
// <Feature>. Utanför en omgång, till exempel i Nytt scenario, gäller fullt läge.
export const ModeContext = createContext('full')

export const useFeature = (feature) => FEATURES[feature].includes(useContext(ModeContext))
