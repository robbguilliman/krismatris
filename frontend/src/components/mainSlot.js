import { createContext } from 'react'

// Platsen i fältet längst ned i spelledarvyn, { element, skip }. Det formulär som gäller just nu
// lägger sin knapp där, se MainAction. null = formuläret visar knappen på sin egen plats.
export const MainSlot = createContext(null)
