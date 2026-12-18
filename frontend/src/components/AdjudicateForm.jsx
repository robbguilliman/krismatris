import { useState } from 'react'
import AiAdvice from './AiAdvice.jsx'
import Button from './Button.jsx'

function CountField({ label, value, onChange }) {
  return (
    <label className="flex items-center justify-between gap-3 text-sm text-muted">
      {label}
      <input
        type="number"
        min="0"
        max="20"
        required
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-16 border border-line bg-night px-2 py-1"
      />
    </label>
  )
}

// Spelledaren anger antalet starka argument. Servern räknar ut modifieraren och slår 2T6.
function AdjudicateForm({ actionId, ability, onAdjudicate }) {
  const [pro, setPro] = useState('0')
  const [counter, setCounter] = useState('0')
  const [useAbility, setUseAbility] = useState(false)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    await onAdjudicate({
      strong_pro: Number(pro),
      strong_counter: Number(counter),
      use_ability: useAbility && Boolean(ability),
    })
    setSaving(false)
  }

  function handleUseAdvice(advice) {
    setPro(String(advice.strong_pro))
    setCounter(String(advice.strong_counter))
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2 border-t border-line pt-3">
      <p className="text-sm text-muted">
        Ett starkt argument är konkret, relevant för läget och realistiskt.
      </p>
      <AiAdvice actionId={actionId} onUse={handleUseAdvice} />
      <CountField label="Antal starka argument för" value={pro} onChange={setPro} />
      <CountField label="Antal starka motargument" value={counter} onChange={setCounter} />
      {ability && (
        <label className="flex items-center gap-3 text-sm">
          <input
            type="checkbox"
            checked={useAbility}
            onChange={(event) => setUseAbility(event.target.checked)}
            className="size-4 accent-accent"
          />
          Använd förmågan, +1
        </label>
      )}
      <p className="text-sm text-muted">
        Två tärningar slås. Starka argument ger +1, starka motargument −1. 7 eller mer lyckas.
        Summan av plus och minus stannar mellan −3 och +3.
      </p>
      <Button disabled={saving}>Avgör</Button>
    </form>
  )
}

export default AdjudicateForm
