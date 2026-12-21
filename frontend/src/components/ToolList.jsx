const TOOLS = [
  ['bjudin', 'Bjud in spelare', 'Länkar och QR-koder'],
  ['ingrip', 'Ingrip', 'Något oväntat händer'],
  ['anteckningar', 'Anteckningar', 'Syns bara för dig'],
  ['tidigare', 'Tidigare drag', 'Vad har hänt?'],
  ['hjalp', 'Så spelar ni', 'Regler och hjälp'],
]

// Det som kan behövas när som helst. Knapparna finns alltid på samma plats.
// noteCount är antalet sparade anteckningar.
function ToolList({ noteCount, onOpen }) {
  return (
    <section aria-label="Verktyg">
      {/* agy */}
      <h2 className="mb-1.5 font-mono text-xs font-bold tracking-widest text-muted uppercase">
        Verktyg
      </h2>
      <div role="group" aria-label="Verktyg" className="grid gap-1.5">
        {TOOLS.map(([id, name, text]) => (
          <button
            key={id}
            type="button"
            onClick={() => onOpen(id)}
            className="border border-line px-3 py-1 text-left font-mono text-sm leading-tight hover:border-accent"
          >
            <span className="block font-bold text-accent">
              {name}
              {id === 'anteckningar' && noteCount > 0 && ` (${noteCount})`}
            </span>
            <span className="text-xs text-muted">{text}</span>
          </button>
        ))}
      </div>
    </section>
  )
}

export default ToolList
