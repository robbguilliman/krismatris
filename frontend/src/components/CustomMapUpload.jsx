import { useRef, useState } from 'react'
import { uploadMapImage } from '../api.js'
import Button from './Button.jsx'
import MapBackdrop from './MapBackdrop.jsx'

const OVERLAYS = [
  { id: 'blank', name: 'Rutnät (A1–H6)', hint: 'Förflyttningar loggas med rutor, t.ex. B3 till D4.' },
  { id: 'hex', name: 'Hexagonnät (A1–H6)', hint: 'Sexkantiga rutor A1 till H6 ovanpå bilden.' },
  { id: 'none', name: 'Fri karta (inget rutnät)', hint: 'Bara bilden. Markörer placeras helt fritt.' },
]

// agy: Uppladdning och förhandsvisning av egen kartbild (PNG, JPG eller WebP, max 5 MB) med val
// av rutnät/hexagonnät ovanpå. Används både i Nytt scenario (steg 2) och under Inställningar i spelet.
function CustomMapUpload({
  imageId,
  overlay,
  zones = [],
  canRemove = false,
  onChange,
  onRemove,
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [warning, setWarning] = useState(null)
  const fileRef = useRef(null)

  async function handleFile(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setError(null)
    setWarning(null)
    setBusy(true)
    try {
      const saved = await uploadMapImage(file)
      setWarning(saved.warning ?? null)
      await onChange({ mapImageId: saved.id, mapOverlay: overlay })
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  async function handleOverlay(nextOverlay) {
    setError(null)
    setBusy(true)
    try {
      await onChange({ mapImageId: imageId, mapOverlay: nextOverlay })
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <div className="space-y-4 border border-line bg-night/60 p-4">
      <div className="space-y-2">
        <p className="font-mono text-sm font-bold text-accent">Egen kartbild</p>
        <p className="text-sm text-muted">
          Välj en PNG-, JPG- eller WebP-bild (högst 5 MB), till exempel en skärmdump av en karta,
          ett sjökort eller en planritning. SVG tillåts inte. Plats och kamera i foton tas bort.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <input
            ref={fileRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={handleFile}
            className="sr-only"
          />
          <Button
            secondary
            type="button"
            disabled={busy}
            onClick={() => fileRef.current?.click()}
          >
            {busy ? 'Laddar upp…' : imageId ? 'Byt kartbild' : 'Välj bildfil'}
          </Button>
          {canRemove && imageId && onRemove && (
            <Button secondary type="button" disabled={busy} onClick={onRemove}>
              Ta bort egen kartbild
            </Button>
          )}
        </div>
        {error && (
          <p role="alert" className="text-sm text-red-400">
            {error}
          </p>
        )}
        {warning && !error && <p className="text-sm text-amber-300">{warning}</p>}
      </div>

      <fieldset>
        <legend className="mb-2 text-sm text-muted">Lager ovanpå kartbilden</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {OVERLAYS.map((option) => (
            <label
              key={option.id}
              className={`cursor-pointer border p-2.5 text-sm has-focus-visible:outline-2 has-focus-visible:outline-accent ${
                overlay === option.id
                  ? 'border-accent bg-accent/10'
                  : 'border-line hover:border-muted'
              }`}
            >
              <input
                type="radio"
                name="mapOverlay"
                className="sr-only"
                checked={overlay === option.id}
                disabled={busy}
                onChange={() => handleOverlay(option.id)}
              />
              <span className="block font-mono font-bold">
                {overlay === option.id && <span aria-hidden="true">✓ </span>}
                {option.name}
              </span>
              <span className="mt-1 block text-xs text-muted">{option.hint}</span>
            </label>
          ))}
        </div>
      </fieldset>

      {imageId && (
        <div className="space-y-1">
          <p className="font-mono text-xs text-muted">Förhandsvisning</p>
          <div className="max-w-xl border border-line">
            <MapBackdrop
              mapTemplate={overlay === 'none' ? 'blank' : overlay}
              mapImageId={imageId}
              mapOverlay={overlay}
              zones={overlay === 'none' ? [] : zones}
            />
          </div>
        </div>
      )}
    </div>
  )
}

export default CustomMapUpload
