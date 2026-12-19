import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

const WARN_TOKENS = 5000

// Samma uppskattning som count_tokens i backend/ai_cost.py.
const countTokens = (text) => Math.round(text.length / 2.5)

// Det som AI:n får veta om scenariot. onSave({ background, criteria }) ger true om det sparades.
function AiMaterial({ background, criteria, onSave }) {
  const [fields, setFields] = useState({ background, criteria })
  const [saving, setSaving] = useState(false)

  const changed = fields.background !== background || fields.criteria !== criteria
  const tokens = countTokens(fields.background + fields.criteria)
  const setField = (name) => (value) => setFields({ ...fields, [name]: value })

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    // Backend tar bort mellanslag i början och slutet, så gör samma sak här.
    const trimmed = { background: fields.background.trim(), criteria: fields.criteria.trim() }
    if (await onSave(trimmed)) setFields(trimmed)
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <p className="text-sm text-muted">
        Gäller bara den här omgången. Skriv inga dolda mål här: AI:ns berättelser visas på
        projektorn.
      </p>
      <TextField
        label="Underlag: det AI:n behöver veta om platsen, resurserna och parterna"
        value={fields.background}
        onChange={setField('background')}
        maxLength={20000}
        multiline
      />
      <TextField
        label="Bedömningskriterier: vad som gör ett argument starkt eller svagt"
        value={fields.criteria}
        onChange={setField('criteria')}
        maxLength={2000}
        multiline
      />
      <p className={`text-sm ${tokens > WARN_TOKENS ? 'text-red-400' : 'text-muted'}`}>
        Ungefär {tokens.toLocaleString('sv-SE')} tokens.
        {tokens > WARN_TOKENS && ' Det är mycket text och gör varje klick dyrare. Korta den gärna.'}
      </p>
      <div className="flex flex-wrap items-center gap-4">
        <Button disabled={saving || !changed}>Spara underlaget</Button>
        {changed && <span className="text-sm text-muted">Osparade ändringar</span>}
      </div>
    </form>
  )
}

export default AiMaterial
