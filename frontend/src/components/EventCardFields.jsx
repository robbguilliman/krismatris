import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'
import { formatModifier } from './cardEffect.js'

const MODIFIERS = [-2, -1, 0, 1, 2]

// Fälten för ett händelsekort. card är { title, text, modifier, [actorField] }, och actors är
// [värde, namn]. Ett tomt värde är alla aktörer.
function EventCardFields({ card, actors, actorField, onChange }) {
  const set = (name) => (value) => onChange({ ...card, [name]: value })

  return (
    <div className="space-y-3">
      <TextField label="Titel" value={card.title} onChange={set('title')} maxLength={60} required />
      <TextField
        label="Vad händer?"
        value={card.text}
        onChange={set('text')}
        maxLength={200}
        multiline
        rows={2}
        required
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField
          label="Plus eller minus på slaget"
          value={card.modifier}
          options={MODIFIERS.map((value) => [value, value === 0 ? 'Ingen' : formatModifier(value)])}
          onChange={(value) => set('modifier')(Number(value))}
        />
        <SelectField
          label="Gäller"
          value={card[actorField] ?? ''}
          options={[['', 'Alla aktörer'], ...actors]}
          onChange={set(actorField)}
        />
      </div>
    </div>
  )
}

export default EventCardFields
