import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import IndicatorChangeForm from './IndicatorChangeForm.jsx'
import IndicatorChangeList from './IndicatorChangeList.jsx'
import IndicatorForm from './IndicatorForm.jsx'
import Popover from './Popover.jsx'
import SectionTitle from './SectionTitle.jsx'
import { deltaColor, formatDelta, indicatorLevel, levelRanges } from './indicatorLevel.js'

const MAX_INDICATORS = 3 // samma gräns som i backend

// Mätarna i en egen ruta. plain tar bort rutan, så att de får plats i projektorvyn. canAdd är true i spelledarvyn. Efter spelets första handling säger en
// regel nej, se OverrideDialog.
// suggestions är förslag på fakta efter en ändring utan handling.
// Utan onChange går mätarna bara att läsa, som i projektorvyn.
// "Justera" är till för ändringar som ingen handling låg bakom, till exempel ett händelsekort.
function IndicatorMeters({
  indicators,
  turn,
  canAdd = false,
  plain = false,
  suggestions,
  onAdd,
  onChange,
  onDelete,
}) {
  const [adjusting, setAdjusting] = useState(false)
  const [explaining, setExplaining] = useState(false)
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
    <section aria-label="Indikatorer">
      <SectionTitle>Indikatorer</SectionTitle>
      <div className={plain ? 'space-y-4' : 'panel space-y-4 p-5'}>
        {onChange && (
          <div className="relative flex flex-wrap items-center gap-x-4 gap-y-2">
            {onChange && indicators.length > 0 && (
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
            {onChange && indicators.length > 0 && (
              <Button
                secondary
                type="button"
                aria-expanded={explaining}
                onClick={() => setExplaining(!explaining)}
              >
                Vad betyder nivåerna? {explaining ? '▴' : '▾'}
              </Button>
            )}
            {showAdd && (
              <Popover label="Lägg till indikator" open={adding} onOpenChange={setAdding}>
                <IndicatorForm onAdd={handleAdd} />
              </Popover>
            )}
          </div>
        )}
        {explaining && (
          <p className="max-w-4xl text-sm text-muted">
            Värdet avgör nivån, och gränserna står under mätaren. När en indikator når Bra eller
            Dåligt är läget så tydligt att appen föreslår ett faktum, som alla kan bygga argument på.
            Osäkert ger inget förslag. Nivån ändrar inte slaget direkt. ▲2 betyder att värdet senast
            höjdes med 2, och ▼2 att det sänktes med 2. Grönt gjorde läget bättre, rött sämre.
          </p>
        )}
        {indicators.length > 0 && (
          <div className="@container">
            <ul className="grid gap-x-8 gap-y-3 @lg:grid-cols-3">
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
                        <span title={latest.reason}>
                          <span className="font-sans text-sm text-muted">Senaste ändring: </span>
                          <span
                            className={`font-bold ${deltaColor(latest.delta, indicator.higher_is_better)}`}
                          >
                            {formatDelta(latest.delta)}
                          </span>
                        </span>
                      )}
                      {onDelete && latest?.turn === turn && (
                        <ConfirmButton
                          key={latest.id} // nästa ändring kräver ett eget andra klick
                          label="Ångra"
                          confirmLabel={`Ja, tillbaka till ${indicator.value - latest.delta}`}
                          onConfirm={() => onDelete(latest.id)}
                        />
                      )}
                    </p>
                    <div aria-hidden="true" className="mt-1 h-2.5 bg-line">
                      <div
                        className={`h-full transition-[width] ${level.bar}`}
                        style={{ width: `${share * 100}%` }}
                      />
                    </div>
                    <div className="mt-1 flex text-center text-xs text-muted">
                      {levelRanges(indicator).map(({ level: range, from, to }) => (
                        <span
                          key={from}
                          style={{ flexGrow: to - from + 1 }}
                          className={`basis-0 border-l border-line first:border-l-0 ${
                            range === level ? `font-bold ${level.text}` : ''
                          }`}
                        >
                          {range.label} <span className="whitespace-nowrap">{`${from}–${to}`}</span>
                        </span>
                      ))}
                    </div>
                  </li>
                )
              })}
            </ul>
          </div>
        )}
        {suggestions && <div className="max-w-xl space-y-3 empty:hidden">{suggestions}</div>}
      </div>
    </section>
  )
}

export default IndicatorMeters
