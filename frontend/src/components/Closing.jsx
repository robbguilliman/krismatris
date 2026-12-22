import { useEffect, useState } from 'react'
import { getReflections } from '../api.js'
import { isOn } from '../features.js'
import ActorNames from './ActorNames.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'

const ASK_EVERY = 3000 // ms mellan frågorna om nya svar

// Avslutningen i fyra steg: avsluta, låt spelarna svara, avslöja målen, gå igenom.
// onFinish får den nya statusen och onReveal avslöjar målen, som också låser spelarnas svar.
function Closing({ report, onFinish, onReveal }) {
  const { scenario, actors, has_secret_goals: hasGoals } = report
  const [answers, setAnswers] = useState(null) // null = inte hämtat än
  const finished = scenario.status === 'finished'
  const locked = scenario.goals_revealed

  useEffect(() => {
    let active = true
    let timer = null
    // Utan kontakt med servern står det senaste antalet kvar.
    async function ask() {
      try {
        const status = await getReflections(scenario.id)
        if (active) setAnswers(status)
      } catch {
        // Behåll senaste antalet vid tillfälligt avbrott.
      }
      if (active && finished && !locked) {
        timer = setTimeout(ask, ASK_EVERY)
      }
    }
    ask()
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [scenario.id, finished, locked])

  const expected = actors.filter(({ id }) => answers?.expected.includes(id))
  const waiting = expected.filter(({ id }) => !answers.answered.includes(id))
  const count = `${expected.length - waiting.length} av ${expected.length} har svarat`

  const warnings = []
  if (waiting.length > 0) {
    warnings.push(`${waiting.map(({ name }) => name).join(', ')} har inte svarat.`)
  }
  if (expected.length > 0) warnings.push('Spelarnas svar låses.')
  if (hasGoals) warnings.push('Målen visas även på projektorn.')
  if (isOn(scenario, 'hidden_tokens')) warnings.push('Dolda markörer visas i analysen.')
  warnings.push('Bara en nollställning tar tillbaka det.')

  return (
    <ol className="panel divide-y divide-line px-5">
      <Step number={1} title="Avsluta omgången" done={finished}>
        <Button
          secondary={finished}
          type="button"
          onClick={() => onFinish(finished ? 'active' : 'finished')}
        >
          {finished ? 'Öppna omgången igen' : 'Avsluta omgång'}
        </Button>
        <p className="text-sm text-muted">
          {finished
            ? 'Omgången ligger under Avslutade omgångar på startsidan.'
            : 'Allt sparas. Spelarna får då tre frågor på sin skärm.'}
        </p>
      </Step>

      <Step number={2} title="Spelarna svarar" done={locked || (finished && waiting.length === 0)}>
        {answers && expected.length === 0 && <p className="text-muted">Ingen aktör har en spelare.</p>}
        {expected.length > 0 && (
          <>
            <p role="status" className="font-mono font-bold text-accent">
              {count}
            </p>
            {finished && waiting.length > 0 && (
              <div className="flex flex-wrap items-center gap-x-3 text-sm">
                {locked ? 'Svarade inte:' : 'Väntar på:'} <ActorNames actors={waiting} />
              </div>
            )}
            <p className="text-sm text-muted">
              {locked
                ? 'Svaren är låsta och visas under Spelarnas svar.'
                : 'Vad de ville, vad de trodde om de andra och vad som överraskade. Svaren visas när de är låsta.'}
            </p>
          </>
        )}
      </Step>

      <Step number={3} title={hasGoals ? 'Avslöja målen' : 'Lås svaren'} done={locked}>
        {locked && <p>{hasGoals ? 'Målen är avslöjade.' : 'Svaren är låsta.'}</p>}
        {!locked && !finished && <p className="text-sm text-muted">Går när omgången är avslutad.</p>}
        {!locked && finished && (
          <ConfirmButton
            asButton
            label={hasGoals ? 'Avslöja dolda mål' : 'Lås svaren'}
            confirmLabel={hasGoals ? 'Ja, avslöja för alla' : 'Ja, lås svaren'}
            note={warnings.join(' ')}
            onConfirm={onReveal}
          />
        )}
        {!locked && finished && expected.length > 0 && <p className="text-sm text-muted">{count}</p>}
      </Step>

      <Step number={4} title="Gå igenom och presentera">
        <p>
          Bedöm målen, gör lärdomar till åtgärder och skriv slutsatserna. Presentationen finns längst
          ned på sidan.
        </p>
      </Step>
    </ol>
  )
}

function Step({ number, title, done = false, children }) {
  return (
    <li className="flex flex-wrap items-center gap-x-5 gap-y-2 py-4">
      <h3 className={`basis-64 font-mono font-bold ${done ? 'text-muted' : ''}`}>
        {number}. {title}
        {done && (
          <span className="ml-2 text-green-400">
            <span aria-hidden="true">✓</span>
            <span className="sr-only">klart</span>
          </span>
        )}
      </h3>
      <div className="flex min-w-0 flex-1 basis-72 flex-wrap items-center gap-x-5 gap-y-2">
        {children}
      </div>
    </li>
  )
}

export default Closing
