import { useState } from 'react'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

const EMPTY_ACTION = {
  description: '',
  desired_result: '',
  pro_arguments: '',
  counter_arguments: '',
}

// Används både för en ny handling och för att redigera en befintlig (skicka in action).
// onSave sparar och ger tillbaka true om det gick bra. onCancel är valfri.
// places är aktörens markörer med zon. De kan läggas in som argument med ett klick.
function ActionForm({ action = EMPTY_ACTION, places = [], onSave, onCancel }) {
  const [fields, setFields] = useState({
    description: action.description,
    desired_result: action.desired_result,
    pro_arguments: action.pro_arguments,
    counter_arguments: action.counter_arguments,
  })
  const [saving, setSaving] = useState(false)

  const setField = (name) => (value) => setFields((current) => ({ ...current, [name]: value }))

  function addPlace({ label, zone }) {
    const text = `${label} är på plats: ${zone.name}.`
    setField('pro_arguments')([fields.pro_arguments, text].filter(Boolean).join('\n'))
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    await onSave(fields)
    setSaving(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <p className="text-sm text-muted">
        Vad gör ni? Vad vill ni uppnå? Varför borde det lyckas?
      </p>
      <TextField
        label="Handling"
        value={fields.description}
        onChange={setField('description')}
        multiline
        required
      />
      <TextField
        label="Önskat resultat"
        value={fields.desired_result}
        onChange={setField('desired_result')}
        multiline
      />
      <TextField
        label="Argument för"
        value={fields.pro_arguments}
        onChange={setField('pro_arguments')}
        multiline
      />
      {places.some((place) => place.zone) && (
        <div className="space-y-2 text-sm text-muted">
          <p>Använd kartan. Vem är nära, och varför spelar det roll?</p>
          {places
            .filter((place) => place.zone)
            .map((place) => (
              <Button
                key={place.label}
                secondary
                type="button"
                title={`Stöder argument om ${place.zone.supports}`}
                onClick={() => addPlace(place)}
              >
                + {place.label}, {place.zone.name}
              </Button>
            ))}
        </div>
      )}
      <TextField
        label="Motargument från övriga"
        value={fields.counter_arguments}
        onChange={setField('counter_arguments')}
        multiline
      />
      <div className="flex items-center gap-3">
        <Button disabled={saving}>Spara handling</Button>
        {onCancel && (
          <Button secondary type="button" onClick={onCancel}>
            Avbryt
          </Button>
        )}
      </div>
    </form>
  )
}

export default ActionForm
