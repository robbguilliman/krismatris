import { useState } from 'react'
import { isAiOff, isBudgetSpent, useAi } from '../aiContext.js'
import { getAdvice } from '../api.js'
import AiPrice from './AiPrice.jsx'
import Button from './Button.jsx'

const SIDES = [
  ['for', 'Argument för'],
  ['mot', 'Motargument'],
]

// AI-rådgivaren föreslår vilka argument som är starka. Inget händer förrän spelledaren
// väljer att använda förslaget, och antalen går att ändra efteråt. advice är det senaste svaret,
// eller null. Det finns i formuläret, som jämför det med spelledarens antal.
function AiAdvice({ actionId, advice, onAdvice, onUse }) {
  const { status, refresh } = useAi()
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  async function handleAsk() {
    setLoading(true)
    setError(null)
    try {
      onAdvice(await getAdvice(actionId))
    } catch (err) {
      setError(err.message)
    }
    setLoading(false)
    refresh() // även ett misslyckat svar kan ha kostat något
  }

  if (isAiOff(status)) return null

  return (
    <div className="space-y-3">
      <Button type="button" secondary disabled={loading || isBudgetSpent(status)} onClick={handleAsk}>
        {loading ? 'Rådgivaren läser' : advice ? 'Fråga AI-rådgivaren igen' : 'Fråga AI-rådgivaren'}
      </Button>
      <AiPrice kind="advice" paid={advice?.cost ?? null} />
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
