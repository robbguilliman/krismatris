import { useState } from 'react'
import Button from './Button.jsx'
import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'

const PRIORITIES = [
  ['hög', 'Hög'],
  ['medel', 'Medel'],
  ['låg', 'Låg'],
]
// Två eller fler ord med stor bokstav kan vara ett namn, men också Region Stockholm.
const LIKE_A_NAME = /^\s*\p{Lu}\p{Ll}+([\s-]+\p{Lu}\p{Ll}+)+\s*$/u

// Skapar eller ändrar en åtgärd. item är åtgärden som ändras, null = en ny. turns är dragen som går
// att välja. Utan turns hämtas dragen från lärdomen. onSave får fälten och kastar fel om det inte går.
function ActionItemForm({ item = null, turns = null, onSave, onClose }) {
  const [text, setText] = useState(item?.text ?? '')
  const [role, setRole] = useState(item?.owner_role ?? '')
  const [priority, setPriority] = useState(item?.priority ?? 'medel')
  const [chosen, setChosen] = useState(item?.turns ?? [])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const maybeName = LIKE_A_NAME.test(role)

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await onSave({ text, owner_role: role, priority, turns: turns && chosen })
      onClose()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const toggleTurn = (turn) =>
    setChosen(chosen.includes(turn) ? chosen.filter((other) => other !== turn) : [...chosen, turn])

  return (
    <form onSubmit={handleSubmit} className="max-w-2xl space-y-4 border border-line bg-night/40 p-4">
      <TextField
        label="Åtgärd"
        value={text}
        onChange={setText}
        placeholder="Vad ska göras?"
        maxLength={200}
        multiline
        rows={2}
        required
      />
      <div>
        <TextField
          label="Ansvarig roll eller funktion"
          value={role}
          onChange={setRole}
          placeholder="Till exempel beredskapssamordnaren"
          maxLength={60}
          required
        />
        <p role="status" className={`mt-1 text-sm ${maybeName ? 'font-bold text-accent' : 'text-muted'}`}>
          {maybeName && 'Är det här ett namn? '}Skriv en roll eller funktion, inte ett namn.
        </p>
      </div>
      <SelectField label="Prioritet" value={priority} options={PRIORITIES} onChange={setPriority} />
      {turns && turns.length > 0 && (
        <fieldset>
          <legend className="text-sm text-muted">Bygger på det som hände i</legend>
          {turns.map((turn) => (
            <label key={turn} className="mr-5 inline-flex items-center gap-2 py-1">
              <input
                type="checkbox"
                checked={chosen.includes(turn)}
                onChange={() => toggleTurn(turn)}
                className="size-4 accent-accent"
              />
              Drag {turn}
            </label>
          ))}
        </fieldset>
      )}
      <div className="flex flex-wrap items-center gap-4">
        <Button disabled={busy || !text.trim() || !role.trim()}>Spara åtgärden</Button>
        <button type="button" className="text-sm underline underline-offset-4" onClick={onClose}>
          Avbryt
        </button>
      </div>
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </form>
  )
}

export default ActionItemForm
