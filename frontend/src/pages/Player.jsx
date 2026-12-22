import { useEffect, useState } from 'react'
import { getMe } from '../api.js'
import { readCode, savePlayerCode } from '../accessCode.js'
import PlayerGame from './PlayerGame.jsx'

// Sidan bakom spelarlänken (#/spela) och lagmedlemmens läslänk (#/lag).
// code finns bara när länken just har öppnats.
function Player({ base = 'spela', code }) {
  const [me, setMe] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)

  useEffect(() => {
    if (code) {
      savePlayerCode(code)
      window.location.replace(`#/${base}`) // koden ska inte stå kvar i adressfältet
      return
    }
    let active = true
    getMe(readCode())
      .then((data) => {
        if (active) setMe(data)
      })
      .catch((err) => {
        if (active) {
          setError(
            err.status === 401 ? 'Länken gäller inte. Be spelledaren om en ny.' : err.message,
          )
        }
      })
    return () => {
      active = false
    }
  }, [base, code])

  if (error) return <p className="text-red-400">{error}</p>
  if (!me) return <p className="text-muted">Hämtar din roll</p>
  if (me.role !== 'player' && me.role !== 'viewer') {
    return <p>Öppna länken som du har fått av spelledaren.</p>
  }

  return (
    <PlayerGame
      actorId={me.actor.id}
      scenarioId={me.scenario.id}
      readOnly={me.role === 'viewer'}
    />
  )
}

export default Player
