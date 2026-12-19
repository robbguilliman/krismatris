// En lista med etikett. options är [värde, text].
function SelectField({ label, value, options, onChange }) {
  return (
    <label className="block">
      <span className="text-sm text-muted">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="mt-1 block w-full border border-line bg-night px-3 py-2"
      >
        {options.map(([option, text]) => (
          <option key={option} value={option}>
            {text}
          </option>
        ))}
      </select>
    </label>
  )
}

export default SelectField
