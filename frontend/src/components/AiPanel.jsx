import { formatKr, isBudgetSpent, useAi } from '../aiContext.js'
import AiMaterial from './AiMaterial.jsx'
import AiSettings from './AiSettings.jsx'
import SectionTitle from './SectionTitle.jsx'

const NO_AI = { key: 'none', name: 'Ingen AI' }
const MODEL_TEXTS = {
  none: 'Knapparna för AI döljs. Kostar inget.',
  haiku: 'Billigast. Prova om kvaliteten räcker.',
  sonnet: 'Förval. Halva priset mot Opus.',
  opus: 'Dyrast, och den mest noggranna.',
}

// Rutan där spelledaren väljer modell, ser kostnaden och ändrar AI:ns underlag.
// onUpdate(ändringar) ger true om det sparades.
function AiPanel({ onUpdate }) {
  const { status, refresh } = useAi()
  if (!status) return null

  const chosen = status.models.find(({ key }) => key === status.model) ?? NO_AI
  const spent = isBudgetSpent(status)

  return (
    <section>
      <SectionTitle>AI och kostnad: {status.off_reason ? 'av' : chosen.name}</SectionTitle>
      <div className="space-y-6">
        <div>
          <p>
            Den här omgången: <strong>{formatKr(status.run_cost)}</strong>. Den här månaden:{' '}
            <strong>{formatKr(status.month_cost)}</strong> av {formatKr(status.budget)}.
          </p>
          <p className={`text-sm ${spent ? 'text-red-400' : 'text-muted'}`}>
            {spent && 'Månadstaket är nått, så AI:n svarar inte. '}
            Taket ändras i backend/.env. Priserna är ungefärliga och räknar med 10 kr per dollar.
          </p>
        </div>

        <section className="space-y-3">
          <h3 className="font-mono text-accent">AI i hela appen</h3>
          <AiSettings onChanged={refresh} />
        </section>

        {status.off_reason === null && <fieldset>
          <legend className="mb-2 font-mono text-accent">Modell</legend>
          <div className="space-y-2">
            {[NO_AI, ...status.models].map(({ key, name, prices }) => (
              <label
                key={key}
                className={`flex cursor-pointer items-start gap-3 border p-3 ${
                  key === status.model
                    ? 'border-accent bg-accent/10'
                    : 'border-line hover:border-accent'
                }`}
              >
                <input
                  type="radio"
                  name="ai-model"
                  checked={key === status.model}
                  onChange={() => onUpdate({ model: key })}
                  className="mt-1 size-4 accent-accent"
                />
                <span>
                  <strong className="font-mono">{name}</strong>
                  <span className="block text-sm text-muted">{MODEL_TEXTS[key]}</span>
                  {prices && (
                    <span className="block text-sm">
                      Råd ca {formatKr(prices.advice.typical)}, berättelse ca{' '}
                      {formatKr(prices.narrative.typical)}, analys efter spelet ca {formatKr(prices.analysis.typical)} per klick
                    </span>
                  )}
                </span>
              </label>
            ))}
          </div>
        </fieldset>}

        <section className="space-y-3">
          <h3 className="font-mono text-accent">AI-underlag</h3>
          <AiMaterial
            background={status.background}
            criteria={status.criteria}
            onSave={onUpdate}
          />
        </section>
      </div>
    </section>
  )
}

export default AiPanel
