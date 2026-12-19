import { useState } from 'react'
import { PlayIcon } from './icons.jsx'

// Startar intromallen direkt. Finns det redan en oavslutad omgång frågar den först.
// openRun är den senaste oavslutade omgången, eller undefined.
function PlayIntro({ template, openRun, onStart, className }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function start() {
    setError(null)
    setBusy(true)
    try {
      await onStart(template.key)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const choice = 'min-h-11 border px-4 py-1 font-mono text-sm font-bold'

  return (
    <>
      <button
        type="button"
        disabled={busy}
        aria-expanded={openRun ? asking : undefined}
        onClick={openRun ? () => setAsking(true) : start}
        className={`${className} bg-accent text-night hover:bg-white`}
      >
        <PlayIcon />
        Spela exemplet: {template.title}
      </button>
      {asking && (
        <div className="order-last flex basis-full flex-wrap items-center gap-3 border border-accent p-4">
          <p className="basis-full">
            Fortsätt omgång {openRun.run_number} eller starta ny? Omgång {openRun.run_number} är i
            drag {openRun.current_turn}.
          </p>
          <a
            href={`#/scenarios/${openRun.id}`}
            className={`${choice} inline-flex items-center border-accent bg-accent text-night hover:bg-white`}
          >
            Fortsätt omgång {openRun.run_number}
          </a>
          <button
            type="button"
            disabled={busy}
            onClick={start}
            className={`${choice} border-accent text-accent hover:bg-accent/10`}
          >
            Starta ny
          </button>
          <button
            type="button"
            onClick={() => setAsking(false)}
            className={`${choice} border-line text-muted hover:border-accent`}
          >
            Avbryt
          </button>
        </div>
      )}
      {error && (
        <p role="alert" className="order-last basis-full text-sm text-red-400">
          {error}
        </p>
      )}
    </>
  )
}

export default PlayIntro
