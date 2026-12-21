import { useEffect } from 'react' // agy
import Feature from './Feature.jsx'
import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'
import { formatModifier } from './cardEffect.js'

const STEPS = [-2, -1, 1, 2]

// Fälten för en spelledarhändelse. fields är { text, fact, indicatorId, delta }.
function ImproviseEvent({ fields, indicators, onChange }) {
  const set = (name) => (value) => onChange({ ...fields, [name]: value })
  const indicator = indicators.find(({ id }) => id === Number(fields.indicatorId))
  // Bara steg som ryms på skalan.
  const stepsFor = ({ value, min_value, max_value }) =>
    STEPS.filter((step) => value + step >= min_value && value + step <= max_value)
  const steps = indicator ? stepsFor(indicator) : []
  const validDelta = steps.includes(fields.delta) ? fields.delta : (steps.at(-1) ?? null)

  // agy: synka steget om indikatorns värde ändrats medan Ingrip-rutan var stängd
  useEffect(() => {
    if (indicator && fields.delta !== validDelta) {
      onChange({ ...fields, delta: validDelta })
    }
  }, [indicator, fields, validDelta, onChange])

  function handleIndicator(indicatorId) {
    const chosen = indicators.find(({ id }) => id === Number(indicatorId))
    onChange({ ...fields, indicatorId, delta: chosen ? stepsFor(chosen).at(-1) : null })
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">
        Något som händer utan att höra till en handling. Texten syns direkt för alla.
      </p>
      <TextField
        label="Vad händer?"
        value={fields.text}
        onChange={set('text')}
        maxLength={300}
        multiline
        required
      />
      <Feature name="facts">
        <TextField
          label="Nytt faktum (valfritt)"
          value={fields.fact}
          onChange={set('fact')}
          maxLength={120}
          placeholder="Till exempel: Hamnen har ström"
        />
      </Feature>
      {indicators.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          <SelectField
            label="Ändra en indikator (valfritt)"
            value={fields.indicatorId}
            options={[
              ['', 'Ingen'],
              ...indicators.map(({ id, name, value }) => [id, `${name}, nu ${value}`]),
            ]}
            onChange={handleIndicator}
          />
          {indicator && (
            <SelectField
              label="Steg"
              value={validDelta ?? ''}
              options={steps.map((step) => [step, formatModifier(step)])}
              onChange={(value) => set('delta')(Number(value))}
            />
          )}
        </div>
      )}
    </div>
  )
}

export default ImproviseEvent
