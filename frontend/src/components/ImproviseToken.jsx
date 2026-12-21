import Feature from './Feature.jsx'
import PlacePicker from './PlacePicker.jsx'
import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'

// Fälten för en ny markör. fields är { label, actorId, confirmed, x, y }.
function ImproviseToken({ fields, scenario, onChange }) {
  const set = (name) => (value) => onChange({ ...fields, [name]: value })
  const token = {
    label: fields.label || 'Ny markör',
    actor_id: fields.actorId ? Number(fields.actorId) : null,
    confirmed: fields.confirmed,
    x: fields.x,
    y: fields.y,
  }

  return (
    <div className="space-y-3">
      <TextField label="Namn" value={fields.label} onChange={set('label')} maxLength={40} required />
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField
          label="Tillhör"
          value={fields.actorId}
          options={[['', 'Ingen (neutral)'], ...scenario.actors.map(({ id, name }) => [id, name])]}
          onChange={set('actorId')}
        />
        <Feature name="hidden_tokens">
          <SelectField
            label="Syns för"
            value={fields.confirmed ? 'alla' : 'dold'}
            options={[
              ['alla', 'Alla (bekräftad)'],
              ['dold', fields.actorId ? 'Bara dig och ägaren (dold)' : 'Bara dig (dold)'],
            ]}
            onChange={(value) => set('confirmed')(value === 'alla')}
          />
        </Feature>
      </div>
      <PlacePicker
        mapTemplate={scenario.map_template}
        mapImageId={scenario.map_image_id}
        mapOverlay={scenario.map_overlay}
        zones={scenario.zones}
        tokens={scenario.tokens}
        actors={scenario.actors}
        token={token}
        onPick={(place) => onChange({ ...fields, ...place })}
      />
    </div>
  )
}

export default ImproviseToken
