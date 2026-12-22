import { useRef, useState } from 'react'
import Button from './Button.jsx'
import KindPicker from './KindPicker.jsx'
import Popover from './Popover.jsx'
import { BulbIcon } from './icons.jsx'
import { MAX_INSIGHT } from './insightKinds.js'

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
        <KindPicker
          value={kind}
          onPick={(value) => {
            setKind(value)
            inputRef.current.focus()
          }}
        />
        <label className="block">
          <span className="text-sm text-muted">
            {actionId ? 'Vad lär vi oss av handlingen?' : 'Vad lär vi oss av draget?'}
          </span>
          <input
            ref={inputRef}
            autoFocus
            required
            maxLength={MAX_INSIGHT}
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="1 kort mening"
            className="mt-1 block w-full border border-line bg-night px-3 py-2 placeholder:text-muted/55"
          />
        </label>
        <div className="flex items-center justify-between gap-3">
          <Button disabled={saving}>Spara</Button>
          <span className="font-mono text-sm text-muted">
            {text.length}/{MAX_INSIGHT}
          </span>
        </div>
      </form>
    </Popover>
  )
}

export default InsightButton
