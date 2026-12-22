import { useState } from 'react'
import Button from './Button.jsx'

// Visas om ett formulär stängdes av en lägesändring medan användaren hade osparad text,
// så inget går förlorat utan chans att läsa upp eller kopiera texten.
function UnsavedDraft({ reason, text, onDismiss }) {
  const [copied, setCopied] = useState(false)

  if (!text) return null

  async function handleCopy() {
    try {
      await navigator.clipboard?.writeText(text)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div
      role="status"
      className="space-y-3 border border-accent/70 bg-night/90 p-3 text-sm"
    >
      <div className="space-y-1">
        <p className="font-mono font-bold text-accent">Osparad text behålls här</p>
        <p className="text-muted">{reason}</p>
      </div>
      <p className="whitespace-pre-line border-l-2 border-accent/60 pl-3 text-ink">{text}</p>
      <div className="flex flex-wrap items-center gap-3">
        <Button secondary type="button" onClick={handleCopy}>
          {copied ? 'Kopierad' : 'Kopiera text'}
        </Button>
        <Button secondary type="button" onClick={onDismiss}>
          Stäng
        </Button>
      </div>
    </div>
  )
}

export default UnsavedDraft
