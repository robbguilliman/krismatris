// Ett textfält med etikett. Med multiline blir det en större textruta.
function TextField({ label, value, onChange, multiline = false, required = false }) {
  const Input = multiline ? 'textarea' : 'input'

  return (
    <label className="block">
      <span className="text-sm text-neutral-300">{label}</span>
      <Input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        required={required}
        rows={multiline ? 3 : undefined}
        className="mt-1 block w-full rounded border border-neutral-700 bg-neutral-900 px-3 py-2"
      />
    </label>
  )
}

export default TextField
