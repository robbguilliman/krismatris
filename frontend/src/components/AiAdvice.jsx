import { useState } from 'react'
import { getAdvice } from '../api.js'
import Button from './Button.jsx'

const SIDES = [
  ['for', 'Argument för'],
  ['mot', 'Motargument'],
]

// AI-rådgivaren föreslår vilka argument som är starka. Inget händer förrän spelledaren
// väljer att använda förslaget, och antalen går att ändra efteråt.
function AiAdvice({ actionId, onUse }) {
  const [advice, setAdvice] = useState(null) // null = inte frågat än
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleAsk() {
    setLoading(true)
    setError(null)
    try {
      setAdvice(await getAdvice(actionId))
    } catch (err) {
      setError(err.message)
    }
    setLoading(false)
  }

  return (
    <div className="space-y-3">
      <Button type="button" secondary disabled={loading} onClick={handleAsk}>
        {loading ? 'Rådgivaren läser' : advice ? 'Fråga AI-rådgivaren igen' : 'Fråga AI-rådgivaren'}
      </Button>
      {!advice && (
        <p className="text-sm text-muted">
          För spelledaren: föreslår vilka argument som är starka. Fråga när motargumenten är
          inskrivna.
        </p>
      )}
      {error && <p className="text-sm text-red-400">{error}</p>}
      {advice && (
        <div className="space-y-3 border border-dashed border-accent p-3 text-sm">
          <p className="font-mono text-accent">AI-förslag. Spelledaren bestämmer.</p>
          {SIDES.map(([side, title]) => (
            <div key={side}>
              <h4 className="font-mono text-muted">{title}</h4>
              <ul className="space-y-2">
                {advice.arguments
                  .filter((item) => item.side === side)
                  .map((item, index) => (
                    <li key={index}>
                      <p>
                        <strong className="font-mono">{item.strong ? 'STARKT' : 'SVAGT'}</strong>{' '}
                        {item.argument}
                      </p>
                      <p className="text-muted">{item.reason}</p>
                    </li>
                  ))}
              </ul>
              {!advice.arguments.some((item) => item.side === side) && <p>Inga angivna.</p>}
            </div>
          ))}
          <div>
            <h4 className="font-mono text-muted">Fråga till gruppen</h4>
            <p>{advice.question}</p>
          </div>
          <p>
            Starka argument: <strong>{advice.strong_pro} för</strong> och{' '}
            <strong>{advice.strong_counter} mot</strong>.
            {advice.strong_pro + advice.strong_counter === 0 &&
              ' AI:n hittade inga starka argument, så de ger varken plus eller minus.'}
          </p>
          <Button type="button" secondary onClick={() => onUse(advice)}>
            Fyll i antalen nedan
          </Button>
        </div>
      )}
    </div>
  )
}

export default AiAdvice
