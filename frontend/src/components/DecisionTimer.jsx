import { useEffect, useState } from 'react'
import Button from './Button.jsx'
import Popover from './Popover.jsx'

const PRESETS = [3, 5, 8, 10] // minuter

function readLeft(scenario) {
  if (scenario.timer_ends_at) {
    return Math.max(0, Math.ceil((Date.parse(scenario.timer_ends_at) - Date.now()) / 1000))
  }
  if (scenario.timer_paused_left !== null && scenario.timer_paused_left !== undefined) {
    return Math.max(0, scenario.timer_paused_left)
  }
  return null
}

function formatClock(seconds) {
  const mins = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

// agy: Mjuk beslutstimer för tidspress i rummet. Låser aldrig inlämningen vid 00:00.
// Utan onChange (projektor och spelarvy) visas bara en kompakt ruta när timern är igång eller pausad.
// Med onChange (spelledarvy) visas en Popover-knapp för att starta, pausa och nollställa.
function DecisionTimer({ scenario, onChange }) {
  const [open, setOpen] = useState(false)
  const [customMinutes, setCustomMinutes] = useState('5')
  const [, setTick] = useState(0)

  const running = Boolean(scenario.timer_ends_at)
  const paused = !running && scenario.timer_paused_left !== null && scenario.timer_paused_left !== undefined

  useEffect(() => {
    if (!running) return
    const id = setInterval(() => setTick((n) => n + 1), 1000)
    return () => clearInterval(id)
  }, [running])

  const left = readLeft(scenario)
  const expired = left === 0 && (running || paused)

  if (!onChange) {
    if (left === null) return null
    const statusText = expired ? 'Tiden är ute' : paused ? 'Nedräkning pausad' : 'Nedräkning pågår'
    return (
      <>
        <p
          className={`inline-flex items-center gap-2 border px-3 py-1 font-mono text-sm font-bold ${
            expired
              ? 'border-amber-400 bg-amber-500/15 text-amber-300'
              : paused
                ? 'border-line bg-night/70 text-muted'
                : 'border-accent/70 bg-accent/10 text-accent'
          }`}
        >
          <span>{expired ? 'Tiden är ute' : paused ? 'Pausad' : 'Tid kvar'}</span>
          <strong className="text-base tabular-nums">{formatClock(left)}</strong>
        </p>
        <span className="sr-only" aria-live="polite">
          {statusText}
        </span>
      </>
    )
  }

  const label =
    left === null
      ? 'Timer'
      : expired
        ? '00:00 · Ute'
        : `${paused ? 'Paus ' : ''}${formatClock(left)}`

  async function run(patch) {
    await onChange(patch)
  }

  function handleCustom(event) {
    event.preventDefault()
    const mins = Number(customMinutes)
    if (!Number.isInteger(mins) || mins < 1 || mins > 120) return
    run({ timer_action: 'start', timer_seconds: mins * 60 })
    setOpen(false)
  }

  return (
    <Popover label={label} align="right" open={open} onOpenChange={setOpen}>
      <div className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-mono text-sm font-bold text-accent">Beslutstimer</h3>
          {left !== null && (
            <span
              className={`font-mono text-base font-bold tabular-nums ${
                expired ? 'text-amber-300' : 'text-ink'
              }`}
            >
              {formatClock(left)}
              {expired ? ' · Tiden är ute' : paused ? ' (pausad)' : ''}
            </span>
          )}
        </div>
        <p className="text-xs text-muted">
          Mjuk nedräkning på projektorn och hos spelarna. Låser aldrig inlämningen vid 00:00.
        </p>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((mins) => (
            <Button
              key={mins}
              secondary
              type="button"
              onClick={() => {
                run({ timer_action: 'start', timer_seconds: mins * 60 })
                setOpen(false)
              }}
            >
              {mins} min
            </Button>
          ))}
        </div>
        <form onSubmit={handleCustom} className="flex items-end gap-2">
          <label className="block flex-1 text-xs text-muted">
            Egen tid (minuter)
            <input
              type="number"
              min="1"
              max="120"
              value={customMinutes}
              onChange={(event) => setCustomMinutes(event.target.value)}
              className="mt-1 block w-full border border-line bg-night px-2 py-1 font-mono text-sm text-ink"
            />
          </label>
          <Button secondary type="submit">
            Starta
          </Button>
        </form>
        {left !== null && (
          <div className="flex flex-wrap gap-2 border-t border-line pt-2">
            {running && !expired && (
              <Button secondary type="button" onClick={() => run({ timer_action: 'pause' })}>
                Pausa
              </Button>
            )}
            {paused && left > 0 && (
              <Button secondary type="button" onClick={() => run({ timer_action: 'resume' })}>
                Fortsätt
              </Button>
            )}
            <Button
              secondary
              type="button"
              onClick={() => {
                run({ timer_action: 'clear' })
                setOpen(false)
              }}
            >
              Nollställ
            </Button>
          </div>
        )}
      </div>
    </Popover>
  )
}

export default DecisionTimer
