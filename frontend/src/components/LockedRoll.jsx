import { useId, useState } from 'react'
import { useFeature } from '../features.js'
import AnnouncedNumber from './AnnouncedNumber.jsx'
import Button from './Button.jsx'
import DicePicker from './DicePicker.jsx'
import MainAction from './MainAction.jsx'
import { formatModifier } from './cardEffect.js'
import { useOwnDice } from './diceChoice.js'
import { gradeForTotal, SUCCESS_THRESHOLD } from './modifier.js'

const isPossible = (roll) => Number.isInteger(roll) && roll >= 2 && roll <= 12

// När siffran är visad är bedömningen låst. Kvar är bara slaget.
// onRoll(fält) avgör handlingen, onUnlock() gör det möjligt att ändra bedömningen igen.
function LockedRoll({ announced, onRoll, onUnlock }) {
  const graded = useFeature('graded_outcome')
  const own = useOwnDice()
  const formId = useId()
  const [text, setText] = useState('')
  const [saving, setSaving] = useState(false)
  const roll = Number(text)
  const total = roll + announced.total

  async function run(call) {
    setSaving(true)
    await call()
    setSaving(false)
  }

  function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    run(() => onRoll(own ? { own_roll: roll } : {}))
  }

  return (
    <form id={formId} onSubmit={handleSubmit} className="max-w-2xl space-y-3 border-t border-line pt-3">
      <AnnouncedNumber announced={announced} />
      <p className="text-sm text-muted">
        Siffran syns nu för alla, och bedömningen är låst.
      </p>
      <DicePicker />
      {own && (
        <label className="flex flex-wrap items-center gap-3">
          Slå två tärningar. Vad blev summan?
          <input
            type="number"
            min="2"
            max="12"
            required
            value={text}
            onChange={(event) => setText(event.target.value)}
            className="w-20 border border-line bg-night px-2 py-1 font-mono text-xl"
          />
        </label>
      )}
      {own && isPossible(roll) && (
        <p className="font-mono" aria-live="polite">
          {roll} {announced.total < 0 ? '−' : '+'} {Math.abs(announced.total)} ={' '}
          <strong>
            {total},{' '}
            {graded
              ? gradeForTotal(total).label.toLowerCase()
              : total >= SUCCESS_THRESHOLD
                ? 'lyckad'
                : 'misslyckad'}
          </strong>
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <MainAction
          form={formId}
          disabled={saving}
          status={`${formatModifier(announced.total)} på slaget. Ni behöver ${SUCCESS_THRESHOLD - announced.total} eller mer.`}
          hint={own ? 'Slå två tärningar och skriv in summan.' : 'Siffran syns för alla.'}
        >
          {own ? 'Spara slaget' : 'Slå tärningarna'}
        </MainAction>
        <Button secondary type="button" disabled={saving} onClick={() => run(onUnlock)}>
          Ändra bedömningen
        </Button>
      </div>
    </form>
  )
}

export default LockedRoll
