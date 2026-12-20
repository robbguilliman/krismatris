import { useEffect, useState } from 'react'
import { getReflections, saveReflection } from '../api.js'
import Button from './Button.jsx'
import ReflectionAnswer from './ReflectionAnswer.jsx'
import TextField from './TextField.jsx'

const MAX_LENGTH = 300 // samma gräns som i models.py

// Spelarens tre frågor efter spelet. Svaret går att ändra tills spelledaren avslöjar målen.
function ReflectionForm({ scenario, me, others }) {
  const [saved, setSaved] = useState(undefined) // undefined = inte hämtat, null = inget svar
  const [error, setError] = useState(null)
  const locked = scenario.goals_revealed

  useEffect(() => {
    let active = true
    getReflections(scenario.id)
      .then(({ own }) => active && setSaved(own))
      .catch((err) => active && setError(err.message))
    return () => {
      active = false
    }
  }, [scenario.id, locked])

  if (saved === undefined) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar dina svar'}</p>
  }
  if (locked) {
    return (
      <div className="space-y-4">
        <p className="text-muted">
          {saved ? 'Svaren är låsta.' : 'Svaren är låsta. Du hann inte svara.'}
        </p>
        {saved && <ReflectionAnswer reflection={saved} actors={others} />}
      </div>
    )
  }
  return (
    <Questions
      saved={saved}
      others={others}
      onSave={async (fields) => setSaved(await saveReflection(scenario.id, me.id, fields))}
    />
  )
}

function Questions({ saved, others, onSave }) {
  const [intent, setIntent] = useState(saved?.intent ?? '')
  const [surprise, setSurprise] = useState(saved?.surprise ?? '')
  const [beliefs, setBeliefs] = useState(() =>
    Object.fromEntries(saved?.beliefs.map(({ actor_id, text }) => [actor_id, text]) ?? []),
  )
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [changed, setChanged] = useState(false) // ändrat sedan det sparades

  const change = (set) => (value) => {
    set(value)
    setChanged(true)
  }
  const isEmpty = ![intent, surprise, ...Object.values(beliefs)].some((text) => text.trim())

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await onSave({
        intent,
        surprise,
        beliefs: others.map(({ id }) => ({ actor_id: id, text: beliefs[id] ?? '' })),
      })
      setChanged(false)
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  const field = { multiline: true, rows: 3, maxLength: MAX_LENGTH }
  return (
    <form onSubmit={handleSubmit}>
      {/* fieldset låser fälten medan svaret sparas, så att inget som skrivs då går förlorat. */}
      <fieldset disabled={busy} className="space-y-5">
        <p>
          Skriv som din roll, inte som dig själv. Svaren visas för alla när spelledaren har låst dem.
          Till dess går de att ändra.
        </p>
        <TextField label="Vad ville ni uppnå?" value={intent} onChange={change(setIntent)} {...field} />
        {others.map((actor) => (
          <TextField
            key={actor.id}
            label={`Vad trodde ni att ${actor.name} ville?`}
            value={beliefs[actor.id] ?? ''}
            onChange={change((text) => setBeliefs((old) => ({ ...old, [actor.id]: text })))}
            {...field}
          />
        ))}
        <TextField
          label="Vad överraskade er?"
          value={surprise}
          onChange={change(setSurprise)}
          {...field}
        />
        <div className="flex flex-wrap items-center gap-4">
          <Button disabled={busy || isEmpty || (saved && !changed)}>
            {saved ? 'Spara ändringen' : 'Lämna svaren'}
          </Button>
          {saved && !changed && (
            <p role="status" className="text-green-400">
              Svaren är sparade.
            </p>
          )}
        </div>
        {error && (
          <p role="alert" className="text-red-400">
            {error}
          </p>
        )}
      </fieldset>
    </form>
  )
}

export default ReflectionForm
