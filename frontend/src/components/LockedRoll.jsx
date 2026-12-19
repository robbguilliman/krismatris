import { useState } from 'react'
import AnnouncedNumber from './AnnouncedNumber.jsx'
import Button from './Button.jsx'
import DicePicker from './DicePicker.jsx'
import { useOwnDice } from './diceChoice.js'
import { SUCCESS_THRESHOLD } from './modifier.js'

const isPossible = (roll) => Number.isInteger(roll) && roll >= 2 && roll <= 12

// När siffran är visad är bedömningen låst. Kvar är bara slaget.
// onRoll(fält) avgör handlingen, onUnlock() gör det möjligt att ändra bedömningen igen.
function LockedRoll({ announced, onRoll, onUnlock }) {
  const own = useOwnDice()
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
    <form onSubmit={handleSubmit} className="max-w-2xl space-y-3 border-t border-line pt-3">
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
            {total}, {total >= SUCCESS_THRESHOLD ? 'lyckad' : 'misslyckad'}
          </strong>
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={saving}>{own ? 'Spara slaget' : 'Avgör'}</Button>
        <Button secondary type="button" disabled={saving} onClick={() => run(onUnlock)}>
          Ändra bedömningen
        </Button>
      </div>
    </form>
  )
}

export default LockedRoll
