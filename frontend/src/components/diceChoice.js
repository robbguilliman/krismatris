import { useSyncExternalStore } from 'react'

// Valet mellan digitala och egna tärningar. Det sparas i webbläsaren och gäller alla
// handlingar, tills spelledaren ändrar det.
const STORAGE_KEY = 'tarningar'
const OWN = 'egna'
const listeners = new Set()

const isOwnDice = () => localStorage.getItem(STORAGE_KEY) === OWN

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function setOwnDice(own) {
  localStorage.setItem(STORAGE_KEY, own ? OWN : 'digitala')
  listeners.forEach((listener) => listener())
}

// true när gruppen slår egna tärningar vid bordet.
export const useOwnDice = () => useSyncExternalStore(subscribe, isOwnDice)
