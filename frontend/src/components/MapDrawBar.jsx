import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import { DRAW_COLORS, DRAW_TOOLS, MAX_ANNOTATIONS } from './mapDrawTools.js'

// agy: Kompakt ritverktygsrad för spelledaren ovanpå kartan.
// Håller kartan ren som en stabskarta: bara fyra vektorformer, fyra färger, kort etikett och lätt att städa.

function MapDrawBar({
  tool,
  onTool,
  color,
  onColor,
  label,
  onLabel,
  count,
  busy,
  onUndo,
  onClear,
  onClose,
}) {
  const activeTool = DRAW_TOOLS.find((item) => item.id === tool) ?? DRAW_TOOLS[0]
  const full = count >= MAX_ANNOTATIONS && tool !== 'erase'

  return (
    <div className="space-y-2 border-b border-line bg-night/70 px-3 py-2.5 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div role="group" aria-label="Ritverktyg" className="flex flex-wrap gap-1.5">
          {DRAW_TOOLS.map((item) => {
            const active = item.id === tool
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                onClick={() => onTool(item.id)}
                className={`border px-2 py-1 font-mono text-xs transition-colors ${
                  active
                    ? 'border-accent bg-accent/15 font-bold text-accent'
                    : 'border-line text-ink hover:border-accent'
                }`}
              >
                {item.label}
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-2">
          <span className="font-mono text-xs text-muted">
            {count}/{MAX_ANNOTATIONS}
          </span>
          <Button secondary type="button" onClick={onClose}>
            Klar
          </Button>
        </div>
      </div>

      {tool !== 'erase' && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
          <div role="group" aria-label="Färg" className="flex items-center gap-1">
            {DRAW_COLORS.map((swatch) => {
              const active = swatch.hex === color
              return (
                <button
                  key={swatch.hex}
                  type="button"
                  title={swatch.name}
                  aria-label={swatch.name}
                  aria-pressed={active}
                  onClick={() => onColor(swatch.hex)}
                  className="flex size-8 items-center justify-center rounded-full"
                >
                  <span
                    style={{ backgroundColor: swatch.hex }}
                    className={`block size-5 rounded-full border-2 transition-transform ${
                      active
                        ? 'scale-110 border-white'
                        : 'border-night opacity-75 hover:opacity-100'
                    }`}
                  />
                </button>
              )
            })}
          </div>

          <input
            type="text"
            maxLength={24}
            value={label}
            onChange={(event) => onLabel(event.target.value)}
            placeholder="Kort etikett (valfritt, t.ex. Avstängd)"
            aria-label="Kort etikett på ritningen"
            className="min-w-44 flex-1 border border-line bg-night px-2 py-1 font-mono text-xs text-ink"
          />
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className={`text-xs ${full ? 'text-amber-300' : 'text-muted'}`}>
          {full
            ? `Högst ${MAX_ANNOTATIONS} ritningar samtidigt. Använd Ta bort eller Ångra först.`
            : activeTool.hint}
        </p>
        {count > 0 && (
          <div className="flex items-center gap-2">
            <Button secondary type="button" disabled={busy} onClick={onUndo}>
              Ångra senaste
            </Button>
            <ConfirmButton
              label="Rensa alla"
              confirmLabel="Ja, rensa"
              onConfirm={onClear}
            />
          </div>
        )}
      </div>
    </div>
  )
}

export default MapDrawBar
