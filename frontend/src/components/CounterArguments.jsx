import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// De andra aktörernas invändningar. onSave finns bara när handlingarna är
// avslöjade och handlingen inte är avgjord. Annars går motargumenten bara att läsa.
function CounterArguments({ text, onSave }) {
  const [draft, setDraft] = useState(null) // null = formuläret är stängt
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const saved = await onSave(draft.trim())
    setSaving(false)
    if (saved) setDraft(null)
  }

  if (onSave && draft !== null) {
    return (
      <form onSubmit={handleSubmit} className="space-y-2">
        <p className="text-sm text-muted">
          Övriga aktörer: vad talar emot? Vad har handlingen inte räknat med?
        </p>
        <TextField
          label="Motargument från övriga"
          value={draft}
          onChange={setDraft}
          placeholder="Korta invändningar"
          multiline
        />
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={saving}>Spara motargument</Button>
          <Button secondary type="button" onClick={() => setDraft(null)}>
            Avbryt
          </Button>
        </div>
      </form>
    )
  }

  return (
    <>
      {text && (
        <div>
          <h4 className="font-mono text-sm text-accent">Motargument</h4>
          <p className="whitespace-pre-line">{text}</p>
        </div>
      )}
      {onSave && (
        <Button secondary onClick={() => setDraft(text)}>
          {text ? 'Ändra motargument' : 'Lägg till motargument'}
        </Button>
      )}
    </>
  )
}

export default CounterArguments
