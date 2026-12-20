import { useState } from 'react'
import { isBudgetSpent, useAi } from '../aiContext.js'
import AiPrice from './AiPrice.jsx'
import Button from './Button.jsx'
import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'

// Valet av modell i Nytt scenario. Det gäller alla AI-knappar där.
export function ModelSelect({ model, onModel }) {
  const { status } = useAi()
  return (
    <div className="max-w-xs">
      <SelectField
        label="Modell"
        value={model}
        options={status.models.map(({ key, name }) => [key, name])}
        onChange={onModel}
      />
    </div>
  )
}

// "Föreslå med AI" fyller i det som är tomt, och "Gör om med AI" ersätter det som finns. onAsk(redo)
// gör anropet och ger kostnaden i kronor. redo är null, eller { comment } när något ska göras om.
// replaces säger vad som ersätts, eller är null när det inte finns något att göra om.
// pickModel visar valet av modell även i rutan för att göra om.
// kind är priset för ett förslag, och redoKind för att göra om.
function AiButtons({
  what,
  kind,
  redoKind = kind,
  wait,
  canSuggest,
  replaces,
  onAsk,
  model,
  onModel,
  pickModel = false,
}) {
  const { status } = useAi()
  const [busy, setBusy] = useState(false)
  const [paid, setPaid] = useState(null)
  const [error, setError] = useState(null)
  const [redoing, setRedoing] = useState(false) // rutan för att göra om är öppen
  const [comment, setComment] = useState('')

  if (!status || status.off_reason) return null
  const isOpen = redoing && replaces !== null

  async function ask(redo) {
    setBusy(true)
    setError(null)
    try {
      setPaid(await onAsk(redo))
      setRedoing(false)
      setComment('')
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  const spent = isBudgetSpent(status)
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <Button
          secondary
          type="button"
          aria-label={`Föreslå med AI: ${what}`}
          disabled={busy || spent || !canSuggest}
          onClick={() => ask(null)}
        >
          {busy && !isOpen ? 'AI:n skriver' : 'Föreslå med AI'}
        </Button>
        {replaces !== null && (
          <Button
            secondary
            type="button"
            aria-label={`Gör om med AI: ${what}`}
            aria-expanded={isOpen}
            disabled={busy || spent}
            onClick={() => setRedoing(!redoing)}
          >
            Gör om med AI
          </Button>
        )}
        {busy && (
          <span role="status" className="text-sm">
            {wait}
          </span>
        )}
      </div>
      {isOpen && (
        <div className="space-y-3 border border-accent bg-accent/10 p-3">
          <TextField
            label="Vad ska bli annorlunda? (valfritt)"
            value={comment}
            onChange={setComment}
            placeholder="Till exempel: mer om sjukvården"
            maxLength={300}
            multiline
            rows={2}
          />
          {pickModel && <ModelSelect model={model} onModel={onModel} />}
          <p className="text-sm">
            {replaces} ersätts, även det ni har skrivit själva. Det går att ångra.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button secondary type="button" disabled={busy} onClick={() => ask({ comment })}>
              {busy ? 'AI:n skriver' : 'Ja, gör om'}
            </Button>
            <Button secondary type="button" disabled={busy} onClick={() => setRedoing(false)}>
              Behåll
            </Button>
          </div>
        </div>
      )}
      <AiPrice kind={isOpen ? redoKind : kind} paid={paid} />
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default AiButtons
