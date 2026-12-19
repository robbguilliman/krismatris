import { setOwnDice, useOwnDice } from './diceChoice.js'

const CHOICES = [
  [false, 'Digitala tärningar'],
  [true, 'Egna tärningar'],
]

// Väljer om appen eller gruppen slår tärningarna.
function DicePicker() {
  const own = useOwnDice()

  return (
    <div role="group" aria-label="Vem slår" className="flex flex-wrap">
      {CHOICES.map(([value, label]) => (
        <button
          key={label}
          type="button"
          aria-pressed={value === own}
          onClick={() => setOwnDice(value)}
          className={`border px-3 py-1 font-mono text-sm ${
            value === own
              ? 'border-accent bg-accent font-bold text-night'
              : 'border-line text-accent hover:border-accent'
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  )
}

export default DicePicker
