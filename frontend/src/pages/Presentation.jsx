import { useCallback, useEffect, useState } from 'react'
import { getDeck } from '../api.js'
import DeckSlide from '../components/DeckSlide.jsx'
import {
  openPresentationChannel,
  PRESENTATION_RETURN_KEY,
} from '../components/presentationChannel.js'

const NEXT_KEYS = ['ArrowRight', 'ArrowDown', 'PageDown', ' ']
const BACK_KEYS = ['ArrowLeft', 'ArrowUp', 'PageUp']
const CORNER = 'bg-night/80 px-3 py-1 font-mono text-sm text-muted hover:text-ink'

const readScale = () => Math.min(window.innerWidth / 1280, window.innerHeight / 720)

// Efterhandsanalysen som bilder i helskärm. Piltangenterna bläddrar, Esc går tillbaka.
// include är källorna som ska med, se DeckPanel.
function Presentation({ scenarioId, include }) {
  const [deck, setDeck] = useState(null) // null = inte hämtad än
  const [error, setError] = useState(null)
  const [index, setIndex] = useState(0)
  const [scale, setScale] = useState(readScale)
  const last = deck ? Math.max(deck.slides.length - 1, 0) : 0
  const safeIndex = Math.min(index, last)

  useEffect(() => {
    let active = true
    getDeck(scenarioId, include)
      .then((next) => {
        if (!active) return
        setDeck(next)
        setIndex((old) => Math.min(old, Math.max(next.slides.length - 1, 0)))
      })
      .catch((err) => active && setError(err.message))
    return () => {
      active = false
    }
  }, [scenarioId, include])

  const close = useCallback(() => {
    if (document.fullscreenElement) document.exitFullscreen()
    const fromProjector = sessionStorage.getItem(PRESENTATION_RETURN_KEY) === 'projector'
    if (fromProjector) {
      sessionStorage.removeItem(PRESENTATION_RETURN_KEY)
      window.location.hash = `#/scenarios/${scenarioId}/projektor`
      return
    }
    window.location.hash = `#/scenarios/${scenarioId}/report`
  }, [scenarioId])

  // Om presentationen körs i projektorfönstret kan spelledaren skicka nya källor direkt hit.
  useEffect(() => {
    if (sessionStorage.getItem(PRESENTATION_RETURN_KEY) !== 'projector') return undefined
    const channel = openPresentationChannel()
    if (!channel) return undefined
    channel.onmessage = (event) => {
      const msg = event.data
      if (!msg || String(msg.scenarioId) !== String(scenarioId)) return
      if (msg.type === 'ping') {
        channel.postMessage({ type: 'pong', scenarioId })
      } else if (msg.type === 'present' && msg.include) {
        channel.postMessage({ type: 'ack', scenarioId })
        window.location.hash = `#/scenarios/${scenarioId}/presentation/${msg.include}`
      }
    }
    channel.postMessage({ type: 'pong', scenarioId })
    return () => {
      channel.postMessage({ type: 'bye', scenarioId })
      channel.close()
    }
  }, [scenarioId])

  useEffect(() => {
    const move = (step) => setIndex((old) => Math.min(Math.max(old + step, 0), last))
    function onKey(event) {
      if (event.key === ' ' && event.target.closest('button')) return // knappen sköter sig själv
      if (NEXT_KEYS.includes(event.key)) move(1)
      else if (BACK_KEYS.includes(event.key)) move(-1)
      else if (event.key === 'Home') setIndex(0)
      else if (event.key === 'End') setIndex(last)
      else if (event.key === 'Escape') close()
      else return
      event.preventDefault()
    }
    const onResize = () => setScale(readScale())
    // I helskärm tar webbläsaren hand om Esc. Då märks det bara på att helskärmen stängs.
    const onFullscreen = () => !document.fullscreenElement && close()
    window.addEventListener('keydown', onKey)
    window.addEventListener('resize', onResize)
    document.addEventListener('fullscreenchange', onFullscreen)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('resize', onResize)
      document.removeEventListener('fullscreenchange', onFullscreen)
    }
  }, [last, close])

  return (
    <main className="group fixed inset-0 z-40 flex items-center justify-center overflow-hidden bg-night text-ink">
      {!deck && <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar bilderna'}</p>}
      {deck && deck.slides[safeIndex] && (
        <div aria-live="polite" style={{ width: 1280 * scale, height: 720 * scale }}>
          <div className="origin-top-left" style={{ transform: `scale(${scale})` }}>
            <DeckSlide slide={deck.slides[safeIndex]} number={safeIndex + 1} count={deck.slides.length} />
          </div>
        </div>
      )}
      {/* Knapparna syns när musen rörs över bilden, vid fokus eller på pekskärmar. */}
      <div className="absolute bottom-2 left-1/2 flex -translate-x-1/2 gap-1 opacity-0 group-hover:opacity-100 focus-within:opacity-100 [@media(hover:none)]:opacity-90">
        <button type="button" className={CORNER} onClick={() => setIndex(Math.max(safeIndex - 1, 0))}>
          Föregående
        </button>
        <button type="button" className={CORNER} onClick={() => setIndex(Math.min(safeIndex + 1, last))}>
          Nästa
        </button>
        <button type="button" className={CORNER} onClick={close}>
          Avsluta
        </button>
      </div>
    </main>
  )
}

export default Presentation
