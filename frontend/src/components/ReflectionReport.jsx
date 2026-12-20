import { useState } from 'react'
import ReflectionAnswer from './ReflectionAnswer.jsx'
import SectionTitle from './SectionTitle.jsx'

// Spelarnas svar efter spelet. Spelledaren kan utesluta ett svar, men aldrig ändra det. Ett uteslutet
// svar visas inte heller här, för att sidan ofta visas på projektorn.
function ReflectionReport({ reflections, actors, onExclude }) {
  const [error, setError] = useState(null)
  if (reflections.length === 0) return null

  async function toggle(reflection) {
    setError(null)
    try {
      await onExclude(reflection.id, !reflection.excluded)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <SectionTitle>Spelarnas svar</SectionTitle>
      <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-4">
        {reflections.map((reflection) => {
          const actor = actors.find(({ id }) => id === reflection.actor_id)
          return (
            <div
              key={reflection.id}
              className="actor-surface space-y-3 p-4"
              style={{ '--actor': actor.color }}
            >
              <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
              {reflection.excluded ? (
                <p className="text-muted">Uteslutet. Svaret finns kvar men visas inte.</p>
              ) : (
                <ReflectionAnswer reflection={reflection} actors={actors} />
              )}
              <button
                type="button"
                className="text-sm text-muted underline underline-offset-4 hover:text-accent"
                onClick={() => toggle(reflection)}
              >
                {reflection.excluded ? 'Ta med igen' : 'Uteslut'}
              </button>
            </div>
          )
        })}
      </div>
      {error && (
        <p role="alert" className="mt-3 text-red-400">
          {error}
        </p>
      )}
    </section>
  )
}

export default ReflectionReport
