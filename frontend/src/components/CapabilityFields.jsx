import Button from './Button.jsx'
import TextField from './TextField.jsx'

const FIELD = 'mt-1 block w-full border border-line bg-night px-3 py-2'

// Fälten för ett förmågekort. capability har samma fält som NEW_CAPABILITY i ActorFields.
function CapabilityFields({ number, capability, onChange, onRemove }) {
  const set = (field) => (value) => onChange({ ...capability, [field]: value })

  return (
    <fieldset className="space-y-3 border border-line p-4">
      <legend className="px-2 font-mono text-sm text-accent">Förmågekort {number}</legend>
      <TextField
        label="Kortets namn"
        value={capability.name}
        onChange={set('name')}
        maxLength={30}
        required
      />
      <TextField
        label="När passar kortet?"
        value={capability.text}
        onChange={set('text')}
        placeholder="Till exempel: handlingar som rör elnätet"
        maxLength={120}
      />
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="block">
          <span className="text-sm text-muted">Typ</span>
          <select
            value={capability.kind}
            onChange={(event) => {
              const kind = event.target.value
              // agy: ett privilegierat kort har uses: null — sätt 1 vid byte till bonus
              onChange({
                ...capability,
                kind,
                ...(kind === 'bonus' && !capability.uses ? { uses: 1 } : {}),
              })
            }}
            className={FIELD}
          >
            <option value="bonus">Bonus</option>
            <option value="privileged">Privilegierat</option>
          </select>
        </label>
        <label className="block">
          <span className="text-sm text-muted">Värde</span>
          <select
            value={capability.value}
            onChange={(event) => set('value')(Number(event.target.value))}
            className={FIELD}
          >
            {[1, 2, 3].map((value) => (
              <option key={value} value={value}>
                +{value}
              </option>
            ))}
          </select>
        </label>
        {capability.kind === 'bonus' ? (
          <label className="block">
            <span className="text-sm text-muted">Antal gånger</span>
            <input
              type="number"
              min="1"
              max="20"
              required
              value={capability.uses ?? ''}
              onChange={(event) => set('uses')(event.target.value)}
              className={FIELD}
            />
          </label>
        ) : (
          <p className="self-end pb-2 text-sm text-muted">Obegränsat antal gånger</p>
        )}
      </div>
      <Button secondary type="button" onClick={onRemove}>
        Ta bort kortet
      </Button>
    </fieldset>
  )
}

export default CapabilityFields
