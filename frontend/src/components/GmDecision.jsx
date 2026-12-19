import { useState } from 'react'
import FoldHeading from './FoldHeading.jsx'
import ReasonField from './ReasonField.jsx'
import { formatModifier } from './cardEffect.js'
import { MINUS, PLUS } from './gmDecision.js'

const OUTCOMES = [
  ['success', 'Lyckad'],
  ['failure', 'Misslyckad'],
]

function Choice({ pressed, onClick, children, ...rest }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={`min-h-9 min-w-9 border-2 px-2 font-mono ${
        pressed ? 'border-accent bg-accent font-bold text-night' : 'border-line hover:border-accent'
      }`}
      {...rest}
    >
      {children}
    </button>
  )
}

// Den hopfällda raden "Spelledarens ingrepp" vid avgörandet. value är
// { adjustment, outcome, reason }. Justering och utfall utan tärning går inte att kombinera.
// Ett klick på det som redan är valt tar bort valet.
function GmDecision({ value, onChange }) {
  const [open, setOpen] = useState(false)
  const { adjustment, outcome, reason } = value
  const active = adjustment !== 0 || outcome !== null

  const choose = (change) => onChange({ ...value, adjustment: 0, outcome: null, ...change })

  return (
    <div>
      <FoldHeading open={open || active} onToggle={() => setOpen(active ? true : !open)}>
        Spelledarens ingrepp
      </FoldHeading>
      {(open || active) && (
        <div className="space-y-3 border border-t-0 border-line p-3">
          <div role="group" aria-label="Justera summan">
            <p className="mb-1 text-sm text-muted">Justera summan</p>
            <div className="flex flex-wrap gap-1">
              {[...MINUS, ...PLUS].map((step) => (
                <Choice
                  key={step}
                  pressed={step === adjustment}
                  onClick={() => choose({ adjustment: step === adjustment ? 0 : step })}
                >
                  {formatModifier(step)}
                </Choice>
              ))}
            </div>
          </div>
          <div role="group" aria-label="Avgör utan tärning">
            <p className="mb-1 text-sm text-muted">Avgör utan tärning</p>
            <div className="flex flex-wrap gap-1">
              {OUTCOMES.map(([name, label]) => (
                <Choice
                  key={name}
                  pressed={name === outcome}
                  onClick={() => choose({ outcome: name === outcome ? null : name })}
                >
                  {label}
                </Choice>
              ))}
            </div>
          </div>
          {active && (
            <ReasonField value={reason} onChange={(text) => onChange({ ...value, reason: text })} />
          )}
        </div>
      )}
    </div>
  )
}

export default GmDecision
