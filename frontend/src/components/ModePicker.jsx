import { MODES } from '../features.js'
import SectionTitle from './SectionTitle.jsx'

// Valet av läge i ett nytt scenario. value är 'grund' eller 'full'.
function ModePicker({ value, onChange }) {
  return (
    <fieldset className="space-y-3">
      <legend className="contents">
        <SectionTitle as="h3">Läge</SectionTitle>
      </legend>
      <div className="grid gap-4 md:grid-cols-2">
        {MODES.map(({ id, name, text }) => (
          <label
            key={id}
            className={`flex cursor-pointer items-start gap-3 border p-4 ${
              id === value ? 'border-accent bg-accent/10' : 'border-line hover:border-accent'
            }`}
          >
            <input
              type="radio"
              name="mode"
              checked={id === value}
              onChange={() => onChange(id)}
              className="mt-1 size-4 accent-accent"
            />
            <span>
              <strong className="font-mono">{name}</strong>
              <span className="block text-sm text-muted">{text}</span>
            </span>
          </label>
        ))}
      </div>
      <p className="text-sm text-muted">
        Reglerna är desamma. Från grundläge kan ni byta till fullt läge mitt i spelet, men inte
        tillbaka.
      </p>
    </fieldset>
  )
}

export default ModePicker
