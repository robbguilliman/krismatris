import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'
import { formatModifier } from './cardEffect.js'

const MODIFIERS = [-2, -1, 0, 1, 2]

// Fälten för ett nytt händelsekort. fields är { title, text, modifier, actorId }.
function ImproviseCard({ fields, actors, turnOpen, onChange }) {
  const set = (name) => (value) => onChange({ ...fields, [name]: value })

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">
        Kortet dras direkt i det här draget.
        {!turnOpen && ' Draget har börjat avgöras, så kortet påverkar bara handlingarna som är kvar.'}
      </p>
      <TextField label="Titel" value={fields.title} onChange={set('title')} maxLength={60} required />
      <TextField
        label="Vad händer?"
        value={fields.text}
        onChange={set('text')}
        maxLength={200}
        multiline
        required
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField
          label="Plus eller minus på slaget"
          value={fields.modifier}
          options={MODIFIERS.map((value) => [value, value === 0 ? 'Ingen' : formatModifier(value)])}
          onChange={(value) => set('modifier')(Number(value))}
        />
        <SelectField
          label="Gäller"
          value={fields.actorId}
          options={[['', 'Alla aktörer'], ...actors.map(({ id, name }) => [id, name])]}
          onChange={set('actorId')}
        />
      </div>
    </div>
  )
}

export default ImproviseCard
