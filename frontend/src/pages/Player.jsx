import { useEffect, useState } from 'react'
import { getMe } from '../api.js'
import { readCode, savePlayerCode } from '../accessCode.js'

// Sidan bakom spelarlänken. code finns bara när länken just har öppnats.
function Player({ code }) {
  const [me, setMe] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)

  useEffect(() => {
    if (code) {
      savePlayerCode(code)
      window.location.replace('#/spela') // koden ska inte stå kvar i adressfältet
      return
    }
    getMe(readCode())
      .then(setMe)
      .catch((err) =>
        setError(err.status === 401 ? 'Länken gäller inte. Be spelledaren om en ny.' : err.message),
      )
  }, [code])

  if (error) return <p className="text-red-400">{error}</p>
  if (!me) return <p className="text-muted">Hämtar din roll</p>
  if (me.role !== 'player') return <p>Öppna länken som du har fått av spelledaren.</p>

  return (
    <main className="mx-auto max-w-2xl">
      <section className="actor-surface space-y-3 p-6" style={{ '--actor': me.actor.color }}>
        <p className="font-mono text-sm tracking-widest text-accent uppercase">Du spelar</p>
        <h1 className="font-mono text-3xl font-bold">{me.actor.name}</h1>
        <p className="text-xl">{me.scenario.title}</p>
        <p className="text-muted">Följ läget på projektorn. Spelledaren leder spelet.</p>
      </section>
    </main>
  )
}

export default Player
