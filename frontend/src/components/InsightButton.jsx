import { useRef, useState } from 'react'
import Button from './Button.jsx'
import Popover from './Popover.jsx'
import { BulbIcon } from './icons.jsx'
import { INSIGHT_KINDS } from './insightKinds.js'

const MAX_TEXT = 200 // samma gräns som i backend

// Fångar en lärdom medan spelet pågår. Utan actionId gäller den hela draget.
// onAdd(insight) returnerar true om insikten sparades.
function InsightButton({ actionId = null, onAdd }) {
  const [open, setOpen] = useState(false)
  // Texten finns kvar om rutan stängs av misstag.
  const [kind, setKind] = useState('insikt')
  const [text, setText] = useState('')
  const [saving, setSaving] = useState(false)
  const inputRef = useRef(null)

  async function handleSubmit(event) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    const saved = await onAdd({ kind, text, action_id: actionId })
    setSaving(false)
    if (!saved) return
    setOpen(false)
    setKind('insikt')
    setText('')
  }

  return (
    <Popover
      open={open}
      onOpenChange={setOpen}
      label={
        <>
          <BulbIcon />
          Markera insikt
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Typ">
          {INSIGHT_KINDS.map(({ value, label }) => (
            <button
              key={value}
              type="button"
              aria-pressed={value === kind}
              onClick={() => {
                setKind(value)
                inputRef.current.focus()
              }}
              className={`border-2 px-3 py-1 ${
                value === kind
                  ? 'border-accent bg-accent font-bold text-night'
                  : 'border-line bg-night hover:border-accent'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <label className="block">
          <span className="text-sm text-muted">
            {actionId ? 'Vad lär vi oss av handlingen?' : 'Vad lär vi oss av draget?'}
          </span>
          <input
            ref={inputRef}
            autoFocus
            required
            maxLength={MAX_TEXT}
            value={text}
            onChange={(event) => setText(event.target.value)}
            className="mt-1 block w-full border border-line bg-night px-3 py-2"
          />
        </label>
        <div className="flex items-center justify-between gap-3">
          <Button disabled={saving}>Spara</Button>
          <span className="font-mono text-sm text-muted">
            {text.length}/{MAX_TEXT}
          </span>
        </div>
      </form>
    </Popover>
  )
}

export default InsightButton
