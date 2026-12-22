const OPTIONS = [
  ['own', 'Egna skärmar'],
  ['local', 'Skriv på denna skärm'],
]

// Växel mellan flerskärmsspel (dolda spelarformulär) och en-skärmsspel (öppna formulär direkt).
function InputModeToggle({ value, onChange }) {
  return (
    <div
      role="group"
      aria-label="Var lämnas handlingar in?"
      className="inline-flex border border-line bg-night text-xs font-mono"
    >
      {OPTIONS.map(([id, label]) => {
        const active = value === id
        return (
          <button
            key={id}
            type="button"
            aria-pressed={active}
            onClick={() => onChange(id)}
            className={`px-3 py-1.5 transition-colors ${
              active ? 'bg-accent font-bold text-night' : 'text-muted hover:text-ink'
            }`}
          >
            {label}
          </button>
        )
      })}
    </div>
  )
}

export default InputModeToggle
