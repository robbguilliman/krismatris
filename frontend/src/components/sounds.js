import { useSyncExternalStore } from 'react'
import { getVolume, isSoundOn } from './soundSettings.js'

// Ljuden. Filerna ligger i public/sounds och deras ursprung står i LJUD.md. backup är ett ljud som
// webbläsaren skapar själv (Web Audio), när filen inte går att hämta eller spela. level dämpar de
// filer som är starkare inspelade än de andra.
const SOUNDS = {
  dice: {
    file: 'tarning.ogg',
    // Tärningarna studsar mot bordet, allt tätare.
    backup: (now) => {
      for (const delay of [0, 0.2, 0.37, 0.51, 0.63, 0.73, 0.81]) {
        noise(now + delay, { frequency: 1400 + Math.random() * 900, length: 0.06, volume: 0.5 })
      }
    },
  },
  success: { file: 'lyckad.ogg', level: 0.7, backup: (now) => stamp(now, 440, 660) },
  failure: { file: 'misslyckad.ogg', level: 0.8, backup: (now) => stamp(now, 260, 180) },
  card: {
    file: 'kort.ogg',
    backup: (now) => {
      noise(now, { frequency: 2600, length: 0.25, volume: 0.35 })
      tone(now + 0.2, { from: 520, to: 780, length: 0.3, volume: 0.08 })
    },
  },
  drop: {
    file: 'markor.ogg',
    backup: (now) => tone(now, { from: 900, to: 600, length: 0.15 }),
  },
  submitted: {
    file: 'inlamnat.ogg',
    level: 0.5,
    backup: (now) => {
      tone(now, { from: 520, length: 0.15, type: 'triangle' })
      tone(now + 0.15, { from: 780, length: 0.3, type: 'triangle' })
    },
  },
  reveal: {
    file: 'avslojas.ogg',
    backup: (now) => {
      for (const delay of [0, 0.12, 0.24]) {
        noise(now + delay, { frequency: 2600, length: 0.15, volume: 0.35 })
      }
    },
  },
  lock: {
    file: 'siffran.ogg',
    level: 0.6,
    backup: (now) => {
      noise(now, { frequency: 1200, length: 0.05, volume: 0.5 })
      tone(now + 0.08, { from: 330, length: 0.2, type: 'triangle' })
    },
  },
  newTurn: {
    file: 'nytt-drag.ogg',
    level: 0.7,
    backup: (now) => tone(now, { from: 220, to: 660, length: 0.5, type: 'triangle' }),
  },
  intervention: {
    file: 'ingrepp.ogg',
    level: 0.5,
    backup: (now) => {
      tone(now, { from: 600, length: 0.15, type: 'triangle' })
      tone(now + 0.2, { from: 600, length: 0.25, type: 'triangle' })
    },
  },
}

export const playDice = () => play('dice')
export const playOutcome = (success) => play(success ? 'success' : 'failure')
export const playCard = () => play('card')
// volume under 1 spelar svagare, till exempel i spelarvyn.
export const playDrop = (volume = 1) => play('drop', volume)
export const playSubmitted = () => play('submitted')
export const playReveal = () => play('reveal')
export const playLock = () => play('lock')
export const playNewTurn = () => play('newTurn')
export const playIntervention = () => play('intervention')

let context = null // skapas vid första klicket, webbläsaren tillåter inget ljud före det
let master = null // volymen för alla ljud
const buffers = {} // de hämtade filerna
const listeners = new Set()

async function load(name) {
  try {
    const response = await fetch(`/sounds/${SOUNDS[name].file}`)
    buffers[name] = await context.decodeAudioData(await response.arrayBuffer())
  } catch {
    // Filen saknas, eller så kan webbläsaren inte läsa formatet. Då används backup.
  }
}

function unlock() {
  if (context) return
  context = new AudioContext()
  master = context.createGain()
  master.connect(context.destination)
  Object.keys(SOUNDS).forEach(load)
  listeners.forEach((listener) => listener())
}
// true = före knappens egen funktion, så att även det första klicket kan ge ljud.
document.addEventListener('click', unlock, true)

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

// true när någon har klickat på sidan, så att den får spela ljud.
export const useSoundReady = () => useSyncExternalStore(subscribe, () => context !== null)

function play(name, volume = 1) {
  if (!context || !isSoundOn()) return
  context.resume() // webbläsaren kan ha pausat ljudet
  master.gain.value = (volume * getVolume()) / 100
  if (!buffers[name]) {
    SOUNDS[name].backup(context.currentTime)
    return
  }
  const source = context.createBufferSource()
  source.buffer = buffers[name]
  const gain = context.createGain()
  gain.gain.value = SOUNDS[name].level ?? 1
  source.connect(gain).connect(master)
  source.start()
}

// Volymen börjar på volume och tonar ut, så att ljudet inte klickar till på slutet.
function fadeOut(start, length, volume) {
  const gain = context.createGain()
  gain.gain.setValueAtTime(volume, start)
  gain.gain.exponentialRampToValueAtTime(0.001, start + length)
  gain.connect(master)
  return gain
}

// En ton som glider från from till to (Hz).
function tone(start, { from, to = from, length, volume = 0.15, type = 'sine' }) {
  const oscillator = context.createOscillator()
  oscillator.type = type
  oscillator.frequency.setValueAtTime(from, start)
  oscillator.frequency.exponentialRampToValueAtTime(to, start + length)
  oscillator.connect(fadeOut(start, length, volume))
  oscillator.start(start)
  oscillator.stop(start + length)
}

// Brus kring en viss frekvens. Kort ger det en knackning, längre ett svisch.
function noise(start, { frequency, length, volume = 0.3 }) {
  const samples = Math.ceil(context.sampleRate * length)
  const buffer = context.createBuffer(1, samples, context.sampleRate)
  const data = buffer.getChannelData(0)
  for (let i = 0; i < samples; i++) data[i] = Math.random() * 2 - 1
  const source = context.createBufferSource()
  source.buffer = buffer
  const filter = context.createBiquadFilter()
  filter.type = 'bandpass'
  filter.frequency.value = frequency
  source.connect(filter).connect(fadeOut(start, length, volume))
  source.start(start)
}

// Stämpeln slår ned, och sedan två toner. Lyckad går uppåt, misslyckad nedåt.
function stamp(now, first, second) {
  tone(now, { from: 130, to: 50, length: 0.2, volume: 0.4 })
  tone(now + 0.15, { from: first, length: 0.18, type: 'triangle' })
  tone(now + 0.3, { from: second, length: 0.4, type: 'triangle' })
}
