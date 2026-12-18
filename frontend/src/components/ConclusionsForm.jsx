import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// onSave sparar texten och kastar ett fel om det inte gick.
function ConclusionsForm({ conclusions, onSave }) {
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

  return (
    <form onSubmit={handleSubmit} className="max-w-3xl space-y-3">
      <TextField label="Vad säger spelet om analysfrågan?" value={text} onChange={setText} multiline />
      <div className="flex items-center gap-4">
        <Button disabled={saving}>Spara slutsatser</Button>
        <span className={error ? 'text-red-400' : 'text-sm text-neutral-400'}>{error ?? status}</span>
      </div>
    </form>
  )
}

export default ConclusionsForm
