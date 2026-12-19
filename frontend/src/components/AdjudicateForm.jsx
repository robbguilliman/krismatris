import { useState } from 'react'
import AiAdvice from './AiAdvice.jsx'
import Button from './Button.jsx'
import CapabilityPicker from './CapabilityPicker.jsx'
import GmDecision from './GmDecision.jsx'
import TextField from './TextField.jsx'
import { decisionFields, NO_DECISION } from './gmDecision.js'
import {
  describeModifier,
  pickCapabilities,
  pickFreely,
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
// själv när handlingen avgörs och slår 2T6. cardEffect är händelsekortens effekt för aktören.
// hand är aktörens förmågekort. Ett förbrukat kort kräver en motivering. wishedIds är de som spelaren önskar.
function AdjudicateForm({ actionId, hand, wishedIds, cardEffect, onAdjudicate }) {
  const [pro, setPro] = useState('0')
  const [counter, setCounter] = useState('0')
  const [chosenIds, setChosenIds] = useState([]) // förmågekort, i den ordning de valdes
  const [decision, setDecision] = useState(NO_DECISION) // spelledarens ingrepp
  const [advice, setAdvice] = useState(null) // AI:ns senaste förslag
  const [adviceReason, setAdviceReason] = useState('')
  const [saving, setSaving] = useState(false)

  const argument = Number(pro) - Number(counter)
  const { adjustment, outcome } = decision
  // Frågan kommer först när spelledaren har fyllt i något, annars syns den direkt efter förslaget.
  const differs =
    advice &&
    (Number(pro) > 0 || Number(counter) > 0) &&
    (Number(pro) !== advice.strong_pro || Number(counter) !== advice.strong_counter)
  const pick = outcome
    ? pickFreely(hand, chosenIds)
    : pickCapabilities(argument, cardEffect, hand, chosenIds, adjustment)
  const capabilitySum = pick.counted.reduce((sum, card) => sum + card.value, 0)
  const { total } = totalModifier(argument, cardEffect, capabilitySum, adjustment)

  function handleToggle(id) {
    setChosenIds(
      chosenIds.includes(id) ? chosenIds.filter((chosen) => chosen !== id) : [...chosenIds, id],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    await onAdjudicate({
      strong_pro: Number(pro),
      strong_counter: Number(counter),
      capability_ids: pick.counted.map((card) => card.id),
      ...decisionFields(decision),
      ...(differs && !outcome ? { advice_reason: adviceReason } : {}),
    })
    setSaving(false)
  }

  function handleUseAdvice(advice) {
    setPro(String(advice.strong_pro))
    setCounter(String(advice.strong_counter))
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-2xl space-y-2 border-t border-line pt-3">
      <p className="text-sm text-muted">
        Före slaget: räkna de starka argumenten och skriv antalen här. Ett starkt argument
        är konkret, relevant för läget och realistiskt.
      </p>
      <AiAdvice
        actionId={actionId}
        advice={advice}
        onAdvice={setAdvice}
        onUse={handleUseAdvice}
      />
      <CountField label="Antal starka argument för" value={pro} onChange={setPro} />
      <CountField label="Antal starka motargument" value={counter} onChange={setCounter} />
      {differs && !outcome && (
        <TextField
          label="Varför ändrade ni AI:ns förslag? (valfritt)"
          value={adviceReason}
          onChange={setAdviceReason}
          maxLength={200}
        />
      )}
      {hand.length > 0 && (
        <CapabilityPicker
          hand={hand}
          pick={pick}
          wishedIds={wishedIds}
          onToggle={handleToggle}
        />
      )}
      <GmDecision value={decision} onChange={setDecision} />
      <p className="border border-line bg-night p-2 font-mono text-sm" aria-live="polite">
        {outcome ? (
          <strong>
            Inget slag görs. Handlingen blir {outcome === 'success' ? 'lyckad' : 'misslyckad'}.
          </strong>
        ) : (
          <>
            {describeModifier(argument, cardEffect, pick.counted, adjustment)} →{' '}
            <strong>ni behöver {SUCCESS_THRESHOLD - total} eller mer på tärningarna</strong>
          </>
        )}
      </p>
      <p className="text-sm text-muted">
        Två tärningar slås. Starka argument ger +1, starka motargument −1. 7 eller mer lyckas.
        Summan av plus och minus stannar mellan −3 och +3.
      </p>
      <Button disabled={saving}>{outcome ? 'Avgör utan tärning' : 'Avgör'}</Button>
    </form>
  )
}

export default AdjudicateForm
