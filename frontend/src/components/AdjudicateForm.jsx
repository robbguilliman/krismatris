import { useState } from 'react'
import AiAdvice from './AiAdvice.jsx'
import Button from './Button.jsx'
import {
  abilityBlockedReason,
  describeModifier,
  SUCCESS_THRESHOLD,
  totalModifier,
} from './modifier.js'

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

// Spelledaren anger antalet starka argument och ser uträkningen direkt. Servern räknar
// själv när handlingen avgörs och slår 2T6. cardEffect är kortens effekt för aktören.
function AdjudicateForm({ actionId, ability, cardEffect, onAdjudicate }) {
  const [pro, setPro] = useState('0')
  const [counter, setCounter] = useState('0')
  const [useAbility, setUseAbility] = useState(false)
  const [saving, setSaving] = useState(false)

  const argument = Number(pro) - Number(counter)
  const blockedReason = abilityBlockedReason(argument, cardEffect)
  const abilityCounts = useAbility && Boolean(ability) && !blockedReason
  const modifier = totalModifier(argument, cardEffect, abilityCounts ? 1 : 0)

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    await onAdjudicate({
      strong_pro: Number(pro),
      strong_counter: Number(counter),
      use_ability: abilityCounts,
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
        <label className={`flex items-center gap-3 text-sm ${blockedReason ? 'text-muted' : ''}`}>
          <input
            type="checkbox"
            checked={abilityCounts}
            disabled={Boolean(blockedReason)}
            onChange={(event) => setUseAbility(event.target.checked)}
            className="size-4 accent-accent"
          />
          Använd förmågan, +1
        </label>
      )}
      {ability && blockedReason && <p className="text-sm text-muted">{blockedReason}</p>}
      <p className="border border-line bg-night p-2 font-mono text-sm" aria-live="polite">
        {describeModifier(modifier)} →{' '}
        <strong>ni behöver {SUCCESS_THRESHOLD - modifier.total} eller mer på tärningarna</strong>
      </p>
      <p className="text-sm text-muted">
        Två tärningar slås. Starka argument ger +1, starka motargument −1. 7 eller mer lyckas.
        Summan av plus och minus stannar mellan −3 och +3.
      </p>
      <Button disabled={saving}>Avgör</Button>
    </form>
  )
}

export default AdjudicateForm
