import { useSyncExternalStore } from 'react'

// Ljudinställningarna. De sparas i webbläsaren och gäller alla fönster i den, till exempel både
// spelledarvyn och projektorn på samma dator.
const ON = 'ljud' // 'på' eller 'av'
const VOLUME = 'ljudvolym' // 0 till 100
const PLACE = 'ljudplats' // vyn som spelar rummets ljud
const START_VOLUME = 70
const listeners = new Set()

export const PROJECTOR = 'projektor'
export const GM_VIEW = 'spelledare'

export const isSoundOn = () => localStorage.getItem(ON) !== 'av'
export const getVolume = () => Number(localStorage.getItem(VOLUME) ?? START_VOLUME)
export const getSoundPlace = () =>
  localStorage.getItem(PLACE) === GM_VIEW ? GM_VIEW : PROJECTOR

function save(key, value) {
  localStorage.setItem(key, value)
  listeners.forEach((listener) => listener())
}

export const setSoundOn = (on) => save(ON, on ? 'på' : 'av')
export const setVolume = (volume) => save(VOLUME, volume)
export const setSoundPlace = (place) => save(PLACE, place)

// Händelsen storage kommer när ett annat fönster har ändrat något.
function subscribe(listener) {
  listeners.add(listener)
  window.addEventListener('storage', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', listener)
  }
}

export const useSoundOn = () => useSyncExternalStore(subscribe, isSoundOn)
export const useVolume = () => useSyncExternalStore(subscribe, getVolume)
export const useSoundPlace = () => useSyncExternalStore(subscribe, getSoundPlace)
