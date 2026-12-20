import { useState } from 'react'
import { isBudgetSpent, useAi } from '../aiContext.js'
import AiPrice from './AiPrice.jsx'
import Button from './Button.jsx'
import SelectField from './SelectField.jsx'

// AI-knappen i Nytt scenario. Den är likadan i varje steg och fyller bara i det som är tomt,
// med modellval, pris och väntetext. onAsk gör anropet och ger
// kostnaden i kronor. children är det som ska stå ovanför knappen.
// onOpen hämtar priserna. Det kräver spelledarkoden, så det görs först när någon vill ha hjälp.
function SetupAi({ title, kind, wait, model, onModel, onAsk, onOpen, disabled, children }) {
  const { status } = useAi()
  const [busy, setBusy] = useState(null) // 'open' hämtar priserna, 'ask' frågar AI:n
  const [paid, setPaid] = useState(null)
  const [error, setError] = useState(null)
  const [opened, setOpened] = useState(false) // klickade på Visa modeller och priser

  async function run(what, work) {
    setBusy(what)
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    }
    setBusy(null)
  }

  if (status?.off_reason && !opened) return null

  return (
    <section className="space-y-3 border border-dashed border-accent/60 p-4">
      <h3 className="font-mono font-bold text-accent">{title}</h3>
      {children}
      {!status && (
        <Button secondary type="button" disabled={busy !== null} onClick={() => run('open', async () => { setOpened(true); await onOpen() })}>
          Visa modeller och priser
        </Button>
      )}
      {status?.off_reason && (
        <p className="text-sm text-muted">
          {status.off_reason}. Det ändras under AI-inställningar längst upp på startsidan.
        </p>
      )}
      {status && !status.off_reason && (
        <div className="space-y-2">
          <div className="max-w-xs">
            <SelectField
              label="Modell"
              value={model}
              options={status.models.map(({ key, name }) => [key, name])}
              onChange={onModel}
            />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button
              secondary
              type="button"
              disabled={busy !== null || disabled || isBudgetSpent(status)}
              onClick={() => run('ask', async () => setPaid(await onAsk()))}
            >
              {busy === 'ask' ? 'AI:n skriver' : 'Föreslå med AI'}
            </Button>
            {busy === 'ask' && (
              <span role="status" className="text-sm">
                {wait}
              </span>
            )}
          </div>
          <AiPrice kind={kind} paid={paid} />
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </section>
  )
}

export default SetupAi
