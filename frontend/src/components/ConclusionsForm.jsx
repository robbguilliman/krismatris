import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Ett stort textfält med egen spara-knapp, för slutsatserna.
// children är en valfri funktion som ritar förslag ovanför fältet. Den får texten och en funktion som
// lägger till en rad i fältet. Raden sparas först med knappen.
// onSave sparar texten och kastar ett fel om det inte gick.
function ConclusionsForm({
  label,
  button,
  conclusions,
  placeholder,
  onSave,
  onDirtyChange,
  children,
}) {
  const [text, setText] = useState(conclusions)
  const [savedText, setSavedText] = useState(conclusions)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  function updateText(next) {
    setText(next)
    onDirtyChange?.(next !== savedText)
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    setError(null)
    try {
      await onSave(text)
      setSavedText(text)
      onDirtyChange?.(false)
    } catch (err) {
      setError(err.message)
    }
    setSaving(false)
  }

  let status = ''
  if (text !== savedText) status = 'Osparade ändringar'
  else if (savedText) status = 'Sparat'

  const addLine = (line) =>
    updateText(text.trim() ? `${text.trimEnd()}\n\n${line}` : line)

  return (
    <>
      {children?.(text, addLine)}
      <form onSubmit={handleSubmit} className="max-w-3xl space-y-3">
        <TextField
          label={label}
          value={text}
          onChange={updateText}
          placeholder={placeholder}
          multiline
        />
        <div className="flex items-center gap-4">
          <Button disabled={saving}>{button}</Button>
          <span className={error ? 'text-red-400' : 'text-sm text-muted'}>{error ?? status}</span>
        </div>
      </form>
    </>
  )
}

export default ConclusionsForm
