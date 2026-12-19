import { useState } from 'react'
import { createLessons } from '../api.js'
import { isBudgetSpent, useAi } from '../aiContext.js'
import AiPrice from './AiPrice.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'

// "Drag 2: ", "Drag 1 och 3: " eller inget, när lärdomen inte hör till något drag.
function turnLabel(turns) {
  if (turns.length === 0) return ''
  if (turns.length === 1) return `Drag ${turns[0]}: `
  return `Drag ${turns.slice(0, -1).join(', ')} och ${turns.at(-1)}: `
}

// Ett stycke i förslaget, med en knapp som lägger till det i slutsatserna.
function Suggestion({ text, conclusions, onAdd }) {
  const added = conclusions.includes(text)
  return (
    <li className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 py-3">
      <p className="min-w-0 flex-1 basis-72 wrap-anywhere">{text}</p>
      {added ? (
        <span className="text-sm text-muted">Finns i slutsatserna</span>
      ) : (
        <button
          type="button"
          className="text-sm text-accent underline underline-offset-4"
          onClick={() => onAdd(text)}
        >
          Lägg till
        </button>
      )}
    </li>
  )
}

// AI:ns förslag på lärdomar, ovanför slutsatserna. Spelledaren väljer vad som ska med.
// conclusions är texten i fältet just nu, onAdd lägger till ett stycke i det.
function LessonsPanel({ scenario, conclusions, onAdd }) {
  const { status, refresh } = useAi()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  if (!status) return null

  const { lessons } = status
  const aiIsOff = status.model === 'none'
  if (aiIsOff && !lessons) return null
  const finished = scenario.status === 'finished'
  const canAsk = !busy && status.has_key && !isBudgetSpent(status)

  async function ask() {
    setBusy(true)
    setError(null)
    try {
      await createLessons(scenario.id)
    } catch (err) {
      setError(err.message)
    }
    await refresh() // hämtar lärdomarna. Även ett misslyckat svar kan ha kostat något
    setBusy(false)
  }

  const parts = lessons && [
    ['Svar på analysfrågan', [lessons.answer]],
    ['Vändpunkter', lessons.turning_points.map(({ turn, text }) => `Drag ${turn}: ${text}`)],
    ['Lärdomar', lessons.lessons.map(({ turns, text }) => turnLabel(turns) + text)],
    ['Det här visar spelet inte', lessons.limits],
  ]

  return (
    <div className="mb-6 max-w-3xl space-y-4 border border-dashed border-accent/60 p-4">
      <h3 className="font-mono font-bold text-accent">Lärdomar, förslag från AI</h3>
      {!lessons && (
        <p>
          AI:n läser hela omgången och föreslår ett svar på analysfrågan, vändpunkter och lärdomar. Ni
          väljer vad som ska med i slutsatserna.
        </p>
      )}
      {lessons && (
        <>
          <p className="text-sm text-muted">
            Skrivet av {lessons.model}. AI:n kan ha fel, så jämför med händelseförloppet. Det ni lägger
            till går att ändra i fältet nedanför.
          </p>
          {scenario.goals_revealed && !lessons.goals_included && (
            <p className="text-sm">De dolda målen är inte med, för de avslöjades efteråt.</p>
          )}
          {parts
            .filter(([, texts]) => texts.length > 0)
            .map(([title, texts]) => (
              <section key={title}>
                <h4 className="font-mono text-sm font-bold">{title}</h4>
                <ul className="divide-y divide-line">
                  {texts.map((text) => (
                    <Suggestion key={text} text={text} conclusions={conclusions} onAdd={onAdd} />
                  ))}
                </ul>
              </section>
            ))}
        </>
      )}
      {!aiIsOff && !finished && (
        <p className="text-sm text-muted">
          {lessons ? 'Omgången är öppnad igen. ' : ''}Avsluta omgången längst ner på sidan först.
        </p>
      )}
      {!aiIsOff && finished && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            {lessons && canAsk && (
              <ConfirmButton
                label="Skriv om lärdomarna"
                confirmLabel="Ja, skriv om"
                note="Det kostar en gång till, och förslaget ovan ersätts. Slutsatserna ändras inte."
                onConfirm={ask}
              />
            )}
            {!lessons && (
              <Button secondary type="button" disabled={!canAsk} onClick={ask}>
                {busy ? 'AI:n skriver' : 'Föreslå lärdomar'}
              </Button>
            )}
            {busy && (
              <span role="status" className="text-sm">
                Det tar 10 till 20 sekunder.
              </span>
            )}
          </div>
          <AiPrice kind="lessons" paid={lessons ? lessons.cost : null} />
          {!status.has_key && (
            <p className="text-sm text-muted">API-nyckel saknas i backend/.env.</p>
          )}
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

export default LessonsPanel
