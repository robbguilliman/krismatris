import { useState } from 'react'
import { useAi } from '../aiContext.js'
import AiButtons, { ModelSelect } from './AiButtons.jsx'
import Button from './Button.jsx'

// AI-rutan överst i steg 1 till 4 i Nytt scenario. children är det som ska stå ovanför knapparna, och
// resten av fälten hör till AiButtons. note är vad AI:n gjorde senast.
// onOpen hämtar priserna. Det kräver spelledarkoden, så det görs först när någon vill ha hjälp.
// onSettings öppnar AI-inställningar direkt när bara API-nyckeln saknas (agy).
function SetupAi({ title, note, onOpen, onSettings, children, ...buttons }) {
  const { status } = useAi()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [opened, setOpened] = useState(false) // klickade på Visa modeller och priser

  async function open() {
    setOpened(true)
    setBusy(true)
    setError(null)
    try {
      await onOpen()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  // agy: visa en diskret genväg när bara API-nyckeln saknas, men fortsätt dölja helt om AI:n är av/låst.
  if (status?.off_reason === 'API-nyckel saknas' && onSettings) {
    return (
      <section className="flex flex-wrap items-center justify-between gap-3 border border-dashed border-line px-4 py-3 text-sm">
        <p className="text-muted">
          <strong className="font-mono text-ink">{title}:</strong> Kräver en API-nyckel från
          Anthropic. AI-hjälpen är valfri — allt går att fylla i själv.
        </p>
        <Button secondary type="button" onClick={onSettings}>
          Öppna AI-inställningar
        </Button>
      </section>
    )
  }

  if (status?.off_reason && !opened) return null

  return (
    <section className="space-y-3 border border-dashed border-accent/60 p-4">
      <h3 className="font-mono font-bold text-accent">{title}</h3>
      {children}
      <AiNote text={note} />
      {!status && (
        <Button secondary type="button" disabled={busy} onClick={open}>
          Visa modeller och priser
        </Button>
      )}
      {status?.off_reason && (
        <p className="text-sm text-muted">
          {status.off_reason}. Det ändras under AI-inställningar längst upp på startsidan.
        </p>
      )}
      {status && !status.off_reason && (
        <ModelSelect model={buttons.model} onModel={buttons.onModel} />
      )}
      <AiButtons {...buttons} />
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </section>
  )
}

export function AiNote({ text }) {
  if (!text) return null
  return (
    <p role="status" className="border border-accent bg-accent/10 p-3 wrap-anywhere">
      {text}
    </p>
  )
}

export default SetupAi
