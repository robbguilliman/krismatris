import { useState } from 'react'
import IndicatorChangeForm from './IndicatorChangeForm.jsx'
import IndicatorChangeList from './IndicatorChangeList.jsx'
import IndicatorForm from './IndicatorForm.jsx'
import Popover from './Popover.jsx'
import { deltaColor, formatDelta, indicatorLevel } from './indicatorLevel.js'

const MAX_INDICATORS = 3 // samma gräns som i backend

// Mätarna i lägesfältet. canAdd är true tills spelets första handling är sparad.
// suggestions är förslag på fakta efter en ändring utan handling.
// "Justera" är till för ändringar som ingen handling låg bakom, till exempel ett händelsekort.
function IndicatorMeters({ indicators, turn, canAdd, suggestions, onAdd, onChange, onDelete }) {
  const [adjusting, setAdjusting] = useState(false)
  const [adding, setAdding] = useState(false)
  const showAdd = canAdd && indicators.length < MAX_INDICATORS

  if (indicators.length === 0 && !showAdd) return null

  async function handleAdd(indicator) {
    const saved = await onAdd(indicator)
    if (saved) setAdding(false)
    return saved
  }

  async function handleChange(id, change) {
    const saved = await onChange(id, { ...change, action_id: null })
    if (saved) setAdjusting(false)
    return saved
  }

  return (
    <section aria-label="Indikatorer" className="relative border-l-2 border-accent pl-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <h2 className="font-mono text-sm tracking-widest text-accent uppercase">Indikatorer</h2>
        {indicators.length > 0 && (
          <Popover label="Justera" open={adjusting} onOpenChange={setAdjusting}>
            <div className="space-y-3">
              <p className="text-sm text-muted">
                För det som inte kom från en handling, till exempel ett händelsekort.
              </p>
              <IndicatorChangeList
                indicators={indicators}
                filter={(change) => change.turn === turn && change.action_id === null}
                onDelete={onDelete}
              />
              <IndicatorChangeForm indicators={indicators} onSave={handleChange} />
            </div>
          </Popover>
        )}
        {showAdd && (
          <Popover label="Lägg till indikator" open={adding} onOpenChange={setAdding}>
            <IndicatorForm onAdd={handleAdd} />
          </Popover>
        )}
      </div>
      {indicators.length > 0 && (
        <ul className="mt-2 grid gap-x-8 gap-y-3 md:grid-cols-3">
          {indicators.map((indicator) => {
            const level = indicatorLevel(indicator)
            const latest = indicator.changes.at(-1)
            const share =
              (indicator.value - indicator.min_value) / (indicator.max_value - indicator.min_value)
            return (
              <li key={indicator.id} title={indicator.description}>
                <p className="wrap-anywhere">{indicator.name}</p>
                <p className="flex flex-wrap items-baseline gap-x-3 font-mono">
                  <span className="text-2xl font-bold">
                    {indicator.value}/{indicator.max_value}
                  </span>
                  <span className={`text-sm font-bold ${level.text}`}>{level.label}</span>
                  {latest && (
                    <span
                      className={`font-bold ${deltaColor(latest.delta, indicator.higher_is_better)}`}
                    >
                      <span className="sr-only">Senaste ändring: </span>
                      {formatDelta(latest.delta)}
                    </span>
                  )}
                </p>
                <div aria-hidden="true" className="mt-1 h-2.5 bg-line">
                  <div
                    className={`h-full transition-[width] ${level.bar}`}
                    style={{ width: `${share * 100}%` }}
                  />
                </div>
              </li>
            )
          })}
        </ul>
      )}
      {suggestions.length > 0 && <div className="mt-3 max-w-xl space-y-3">{suggestions}</div>}
    </section>
  )
}

export default IndicatorMeters
