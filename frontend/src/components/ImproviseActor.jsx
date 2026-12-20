import TextField from './TextField.jsx'

// Fälten för en ny aktör. fields är { name, goal, color }.
function ImproviseActor({ fields, revealed, onChange }) {
  const set = (name) => (value) => onChange({ ...fields, [name]: value })

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">
        Du styr aktören och lägger dess handlingar. Den får ingen spelarlänk.
        {revealed
          ? ' Handlingarna är redan visade, så aktören är med från nästa drag.'
          : ' Den ska lägga en handling redan i det här draget.'}
      </p>
      <TextField label="Namn" value={fields.name} onChange={set('name')} maxLength={60} required />
      <TextField label="Mål" value={fields.goal} onChange={set('goal')} maxLength={500} />
      <label className="flex items-center gap-3 text-sm text-muted">
        Färg
        <input
          type="color"
          value={fields.color}
          onChange={(event) => set('color')(event.target.value)}
          className="h-9 w-16 cursor-pointer"
        />
      </label>
    </div>
  )
}

export default ImproviseActor
