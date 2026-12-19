import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Ett stort textfält med egen spara-knapp, för slutsatser och anteckningar.
// children är en valfri funktion som ritar förslag ovanför fältet. Den får texten och en funktion som
// lägger till en rad i fältet. Raden sparas först med knappen.
// onSave sparar texten och kastar ett fel om det inte gick.
function ConclusionsForm({ label, button, conclusions, onSave, children }) {
  const [text, setText] = useState(conclusions)
  const [savedText, setSavedText] = useState(conclusions)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    setError(null)
    try {
      await onSave(text)
      setSavedText(text)
    } catch (err) {
      setError(err.message)
    }
    setSaving(false)
  }

  let status = ''
  if (text !== savedText) status = 'Osparade ändringar'
  else if (savedText) status = 'Sparat'

  const addLine = (line) => setText((old) => (old.trim() ? `${old.trimEnd()}\n\n${line}` : line))

  return (
    <>
      {children?.(text, addLine)}
      <form onSubmit={handleSubmit} className="max-w-3xl space-y-3">
        <TextField label={label} value={text} onChange={setText} multiline />
        <div className="flex items-center gap-4">
          <Button disabled={saving}>{button}</Button>
          <span className={error ? 'text-red-400' : 'text-sm text-muted'}>{error ?? status}</span>
        </div>
      </form>
    </>
  )
}

export default ConclusionsForm
