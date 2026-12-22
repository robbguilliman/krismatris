import { useEffect, useState } from 'react'
import { getMe } from '../api.js'
import { readCode, savePlayerCode } from '../accessCode.js'
import ScribeGame from './ScribeGame.jsx'

// Sidan bakom sekreterarlänken (#/sekreterare/<kod>). Låst till en enda omgång.
function Scribe({ code }) {
  const [me, setMe] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (code) {
      savePlayerCode(code)
      window.location.replace('#/sekreterare') // koden ska inte stå kvar i adressfältet
      return
    }
    getMe(readCode())
      .then(setMe)
      .catch((err) =>
        setError(
          err.status === 401
            ? 'Sekreterarlänken gäller inte. Be spelledaren om länken igen.'
            : err.message,
        ),
      )
  }, [code])

  if (error) return <p className="text-red-400">{error}</p>
  if (!me) return <p className="text-muted">Hämtar din roll</p>
  if (me.role !== 'scribe') {
    return <p>Öppna sekreterarlänken som du har fått av spelledaren.</p>
  }

  return <ScribeGame scenarioId={me.scenario.id} />
}

export default Scribe
