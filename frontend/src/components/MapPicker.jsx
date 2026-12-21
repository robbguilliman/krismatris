import MapPreview from './MapPreview.jsx'
import { capitalize } from './setupDraft.js'

// Välj en av de färdiga kartorna, en egen bild eller ingen. maps är kartmallarna från backend.
// value är mallens id, 'custom' för egen bild, null för ingen karta, eller undefined om inget är valt.
function MapPicker({ maps, value, allowCustom = false, onChange }) {
  const options = [
    ...maps,
    ...(allowCustom ? [{ id: 'custom', name: 'egen kartbild' }] : []),
    { id: null, name: 'ingen karta i appen' },
  ]

  return (
    <fieldset>
      <legend className="mb-2">Karta</legend>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {options.map((map) => (
          <label
            key={map.id ?? 'none'}
            className={`cursor-pointer space-y-2 border p-2 text-sm has-focus-visible:outline-2 has-focus-visible:outline-accent ${
              value === map.id ? 'border-accent bg-accent/10' : 'border-line hover:border-muted'
            }`}
          >
            <input
              type="radio"
              name="map"
              className="sr-only"
              checked={value === map.id}
              onChange={() => onChange(map.id)}
            />
            {map.id === 'custom' ? (
              <span className="flex aspect-[5/4] items-center justify-center border border-dashed border-accent/60 bg-night/70 p-2 text-center font-mono text-xs text-accent">
                Ladda upp PNG, JPG eller WebP
              </span>
            ) : map.id ? (
              <MapPreview mapTemplate={map.id} zones={map.slots} />
            ) : (
              <span className="flex aspect-[5/4] items-center justify-center border border-dashed border-line p-2 text-center text-muted">
                Utan karta, eller med en egen i rummet
              </span>
            )}
            <span className="block font-mono font-bold">
              {value === map.id && <span aria-hidden="true">✓ </span>}
              {capitalize(map.name)}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

export default MapPicker
