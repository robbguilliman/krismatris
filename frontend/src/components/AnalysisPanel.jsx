import { useState } from 'react'
import { createAnalysis } from '../api.js'
import { isBudgetSpent, useAi } from '../aiContext.js'
import AiPrice from './AiPrice.jsx'
import AnalysisPart from './AnalysisPart.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'

// AI-analysen av en avslutad omgång. Spelledaren godkänner, ändrar eller stryker varje del, och bara
// det godkända kommer med i presentationen. Speldatan ändras aldrig.
function AnalysisPanel({ report, onAddItem }) {
  const { status, refresh } = useAi()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const { scenario, actors } = report
  const { analysis } = status
  const aiIsOff = status.model === 'none'
  const isDone = analysis.length > 0

  let missing = null // det som måste göras före frågan
  if (status.off_reason) missing = `${status.off_reason}. Det ändras i rutan AI och kostnad i spelet.`
  else if (aiIsOff) missing = 'AI:n är avstängd i den här omgången. Välj en modell i rutan AI och kostnad i spelet.'
  else if (scenario.status !== 'finished') missing = 'Avsluta omgången först, under Avslutningen högst upp på sidan.'
  else if (report.has_secret_goals && !scenario.goals_revealed)
    missing = 'Avslöja de dolda målen först, under Avslutningen högst upp på sidan.'
  const canAsk = !busy && !missing && !isBudgetSpent(status)

  async function ask() {
    setBusy(true)
    setError(null)
    try {
      await createAnalysis(scenario.id)
    } catch (err) {
      setError(err.message)
    }
    await refresh() // hämtar delarna. Även ett misslyckat svar kan ha kostat något
    setBusy(false)
  }

  const approved = analysis.filter(({ status: state }) => state === 'godkänd').length
  const skipped = actors.filter(({ id }) => !analysis.some(({ actor_id }) => actor_id === id))

  return (
    <div className="panel max-w-4xl space-y-4 p-5">
      {!isDone && (
        <p>
          AI:n läser spelets logg och ert AI-underlag. Den föreslår en analys per aktör, lärdomar och ett
          svar på analysfrågan. Ni granskar varje del innan någon annan ser den.
        </p>
      )}
      {isDone && (
        <>
          <p>
            {approved} av {analysis.length} delar är godkända. Bara godkända delar kommer med i
            presentationen.
          </p>
          <p className="text-sm text-muted">
            Skriven av {analysis[0].model}. AI:n kan ha fel, så jämför med händelseförloppet. Visar ni den
            här sidan på projektorn ser alla även det som inte är godkänt.
          </p>
          {skipped.length > 0 && (
            <p className="text-sm">
              AI:n skrev ingen analys av {skipped.map(({ name }) => name).join(', ')}.
            </p>
          )}
          <ul className="space-y-3">
            {analysis.map((part) => (
              <AnalysisPart
                key={part.id}
                part={part}
                items={report.action_items}
                onChanged={refresh}
                onAddItem={onAddItem}
              />
            ))}
          </ul>
        </>
      )}
      {missing && <p className="text-sm text-muted">{missing}</p>}
      {!missing && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            {!isDone && (
              <Button secondary type="button" disabled={!canAsk} onClick={ask}>
                {busy ? 'AI:n skriver' : 'Skapa AI-analys'}
              </Button>
            )}
            {isDone && canAsk && (
              <ConfirmButton
                label="Gör om hela analysen"
                confirmLabel="Ja, gör om"
                note="Det kostar en gång till. Alla delar ersätts, även de som ni har ändrat eller godkänt."
                onConfirm={ask}
              />
            )}
            {busy && (
              <span role="status" className="text-sm">
                Det kan ta upp till någon minut.
              </span>
            )}
          </div>
          <AiPrice kind="analysis" paid={isDone ? analysis[0].cost : null} />
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm wrap-anywhere text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default AnalysisPanel
