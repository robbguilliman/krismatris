import { useContext, useId, useState } from 'react'
import { useFeature } from '../features.js'
import AiAdvice from './AiAdvice.jsx'
import CapabilityPicker from './CapabilityPicker.jsx'
import DicePicker from './DicePicker.jsx'
import GmDecision from './GmDecision.jsx'
import GradeScale from './GradeScale.jsx'
import LockedRoll from './LockedRoll.jsx'
import MainAction from './MainAction.jsx'
import TextField from './TextField.jsx'
import { formatModifier } from './cardEffect.js'
import { useOwnDice } from './diceChoice.js'
import { decisionFields, readDecision } from './gmDecision.js'
import { MainSlot } from './mainSlot.js'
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
// själv när handlingen avgörs och slår 2T6, om gruppen inte slår egna tärningar. Då låses
// bedömningen först (onLock), och siffran visas för alla. cardEffect är händelsekortens effekt för aktören.
// hand är aktörens förmågekort. Ett förbrukat kort kräver en motivering. wishedIds är de som spelaren önskar.
function AdjudicateForm({
  action,
  hand,
  wishedIds,
  cardEffect,
  mutualPartner = null,
  mutualPartnerAction = null,
  onAdjudicate,
  onLock,
  onUnlock,
}) {
  const locked = action.assessment // finns redan om sidan laddas om när siffran är visad
  const [pro, setPro] = useState(String(locked?.strong_pro ?? 0))
  const [counter, setCounter] = useState(String(locked?.strong_counter ?? 0))
  const [chosenIds, setChosenIds] = useState(locked?.capability_ids ?? []) // i den ordning de valdes
  const [coordinationBonus, setCoordinationBonus] = useState(
    Boolean(locked?.coordination_bonus),
  )
  const [decision, setDecision] = useState(() => readDecision(locked)) // spelledarens ingrepp
  const ownDice = useOwnDice()
  const [advice, setAdvice] = useState(null) // AI:ns senaste förslag
  const [adviceReason, setAdviceReason] = useState('')
  const [saving, setSaving] = useState(false)
  const graded = useFeature('graded_outcome')
  const canCoordinate = useFeature('coordination')
  const coordination = canCoordinate && mutualPartner && coordinationBonus ? 1 : 0

  const formId = useId()
  const inBar = useContext(MainSlot) !== null // summan visas då bredvid huvudknappen

  const argument = Number(pro) - Number(counter)
  const { adjustment, outcome } = decision
  // Frågan kommer först när spelledaren har fyllt i något, annars syns den direkt efter förslaget.
  const differs =
    advice &&
    (Number(pro) > 0 || Number(counter) > 0) &&
    (Number(pro) !== advice.strong_pro || Number(counter) !== advice.strong_counter)
  const pick = outcome
    ? pickFreely(hand, chosenIds)
    : pickCapabilities(argument, cardEffect, hand, chosenIds, adjustment, coordination)
  const capabilitySum = pick.counted.reduce((sum, card) => sum + card.value, 0)
  const { total } = totalModifier(argument, cardEffect, capabilitySum, adjustment, coordination)

  function handleToggle(id) {
    setChosenIds(
      chosenIds.includes(id) ? chosenIds.filter((chosen) => chosen !== id) : [...chosenIds, id],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const save = ownDice && !outcome ? onLock : onAdjudicate
    await save({
      strong_pro: Number(pro),
      strong_counter: Number(counter),
      capability_ids: pick.counted.map((card) => card.id),
      coordination_bonus: Boolean(coordination),
      ...decisionFields(decision),
      ...(differs && !outcome ? { advice_reason: adviceReason } : {}),
    })
    setSaving(false)
  }

  function handleUseAdvice(advice) {
    setPro(String(advice.strong_pro))
    setCounter(String(advice.strong_counter))
  }

  if (action.announced) {
    return <LockedRoll announced={action.announced} onRoll={onAdjudicate} onUnlock={onUnlock} />
  }

  const sum = outcome
    ? ''
    : describeModifier(argument, cardEffect, pick.counted, adjustment, coordination)
  const need = outcome
    ? `Inget slag görs. Handlingen blir ${outcome === 'success' ? 'lyckad' : 'misslyckad'}.`
    : `${formatModifier(total)} på slaget. Ni behöver ${SUCCESS_THRESHOLD - total} eller mer.`

  return (
    <form
      id={formId}
      onSubmit={handleSubmit}
      className="max-w-2xl space-y-2 border-t border-line pt-3"
    >
      <p className="text-sm text-muted">
        Före slaget: räkna de starka argumenten och skriv antalen här. Ett starkt argument
        är konkret, relevant för läget och realistiskt.
      </p>
      <AiAdvice
        actionId={action.id}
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
      {canCoordinate && mutualPartner && !outcome && (
        <label className="flex items-start gap-2.5 border border-emerald-400/50 bg-emerald-500/10 p-2.5 text-sm">
          <input
            type="checkbox"
            checked={coordinationBonus}
            onChange={(event) => setCoordinationBonus(event.target.checked)}
            className="mt-1 size-4 accent-emerald-400"
          />
          <span>
            <strong className="font-mono text-emerald-300">
              Godkänn samordning med {mutualPartner.name} (+1)
            </strong>
            <span className="block text-xs text-muted">
              Båda valde varandra i draget. Bocka i om handlingarna faktiskt drar åt samma håll i
              sak.
            </span>
            {mutualPartnerAction?.description && (
              <span className="mt-1.5 block whitespace-pre-line border-l-2 border-emerald-400/60 pl-2 text-xs text-ink">
                <strong className="font-mono text-emerald-300">{mutualPartner.name}s handling:</strong>{' '}
                {mutualPartnerAction.description}
              </span>
            )}
          </span>
        </label>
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
      {!inBar && (
        <p className="border border-line bg-night p-2 font-mono text-sm" aria-live="polite">
          {sum && `${sum} → `}
          <strong>{need}</strong>
        </p>
      )}
      <p className="text-sm text-muted">
        Två tärningar slås. Starka argument ger +1, starka motargument −1. 7 eller mer lyckas.
        Summan av plus och minus stannar mellan −3 och +3.
        {graded &&
          !outcome &&
          ' Du räknar inget extra före slaget – efter slaget visar appen vilken nivå slutsumman landade på och vad som tillförs i sammanfattningen.'}
      </p>
      {graded && !outcome && <GradeScale collapsible />}
      {!outcome && <DicePicker />}
      {!outcome && ownDice && (
        <p className="text-sm text-muted">
          Visa siffran för alla, slå tärningarna vid bordet och skriv in summan.
        </p>
      )}
      <MainAction form={formId} disabled={saving} status={need} hint={sum}>
        {outcome ? 'Avgör utan tärning' : ownDice ? 'Visa siffran' : 'Slå tärningarna'}
      </MainAction>
    </form>
  )
}

export default AdjudicateForm
