// Korta ljudeffekter som webbläsaren skapar själv (Web Audio). Inga ljudfiler behövs.

const STORAGE_KEY = 'ljud'
let context = null // skapas vid första ljudet, eftersom webbläsaren kräver ett klick först

export const isSoundOn = () => localStorage.getItem(STORAGE_KEY) !== 'av'
export const setSoundOn = (on) => localStorage.setItem(STORAGE_KEY, on ? 'på' : 'av')

// Kör play med ljudkontexten och starttiden, om ljudet är på.
function withSound(play) {
  if (!isSoundOn()) return
  context ??= new AudioContext()
  context.resume()
  play(context.currentTime)
}

// Volymen börjar på volume och tonar ut, så att ljudet inte klickar till på slutet.
function fadeOut(start, length, volume) {
  const gain = context.createGain()
  gain.gain.setValueAtTime(volume, start)
  gain.gain.exponentialRampToValueAtTime(0.001, start + length)
  gain.connect(context.destination)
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

// Tärningar som studsar allt tätare och stannar efter knappt en sekund.
export const playDice = () =>
  withSound((now) => {
    for (const delay of [0, 0.2, 0.37, 0.51, 0.63, 0.73, 0.81]) {
      noise(now + delay, { frequency: 1400 + Math.random() * 900, length: 0.06, volume: 0.5 })
    }
  })

// Stämpeln slår ned. Lyckad går uppåt, misslyckad nedåt.
export const playOutcome = (success) =>
  withSound((now) => {
    tone(now + 0.2, { from: 130, to: 50, length: 0.2, volume: 0.4 })
    const [first, second] = success ? [440, 660] : [260, 180]
    tone(now + 0.35, { from: first, length: 0.18, type: 'triangle' })
    tone(now + 0.5, { from: second, length: 0.4, type: 'triangle' })
  })

export const playCard = () =>
  withSound((now) => {
    noise(now, { frequency: 2600, length: 0.25, volume: 0.35 })
    tone(now + 0.2, { from: 520, to: 780, length: 0.3, volume: 0.08 })
  })

export const playDrop = () =>
  withSound((now) => tone(now, { from: 900, to: 600, length: 0.15, volume: 0.15 }))
