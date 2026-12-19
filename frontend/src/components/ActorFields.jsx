import Button from './Button.jsx'
import CapabilityFields from './CapabilityFields.jsx'
import TextField from './TextField.jsx'
import { MAX_CAPABILITIES } from './setupDraft.js'

const NEW_CAPABILITY = { name: '', text: '', kind: 'bonus', value: 1, uses: 1 }

// Fälten för en aktör. actor har samma fält som newActor i setupDraft.js.
function ActorFields({ actor, onChange }) {
  const set = (field) => (value) => onChange({ ...actor, [field]: value })
  const { capabilities } = actor
  const setCapabilities = set('capabilities')

  return (
    <div className="space-y-3">
      <TextField label="Namn" value={actor.name} onChange={set('name')} maxLength={60} required />
      <TextField label="Mål" value={actor.goal} onChange={set('goal')} maxLength={500} />
      <TextField
        label="Dolt mål (valfritt, syns inte på projektorn)"
        value={actor.secret_goal}
        onChange={set('secret_goal')}
        maxLength={500}
      />
      <label className="flex items-center gap-3 text-sm text-muted">
        Färg
        <input
          type="color"
          value={actor.color}
          onChange={(event) => set('color')(event.target.value)}
          className="h-9 w-16 cursor-pointer"
        />
      </label>
      {capabilities.map((capability, index) => (
        <CapabilityFields
          key={index}
          number={index + 1}
          capability={capability}
          onChange={(changed) =>
            setCapabilities(capabilities.map((card, i) => (i === index ? changed : card)))
          }
          onRemove={() => setCapabilities(capabilities.filter((_, i) => i !== index))}
        />
      ))}
      {capabilities.length < MAX_CAPABILITIES && (
        <div className="space-y-1">
          <Button
            secondary
            type="button"
            onClick={() => setCapabilities([...capabilities, NEW_CAPABILITY])}
          >
            Nytt förmågekort
          </Button>
          <p className="text-sm text-muted">
            Valfritt, högst {MAX_CAPABILITIES} per aktör. Ger plus på slag där kortet passar.
          </p>
        </div>
      )}
    </div>
  )
}

export default ActorFields
