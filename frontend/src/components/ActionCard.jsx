import { useState } from 'react'
import ActionForm from './ActionForm.jsx'
import AdjudicateForm from './AdjudicateForm.jsx'
import Button from './Button.jsx'
import CapabilityChip from './CapabilityChip.jsx'
import CounterArguments from './CounterArguments.jsx'
import FactResult from './FactResult.jsx'
import IndicatorImpact from './IndicatorImpact.jsx'
import InsightButton from './InsightButton.jsx'
import MoveList from './MoveList.jsx'
import MoveToken from './MoveToken.jsx'
import Narrative from './Narrative.jsx'
import Outcome from './Outcome.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import SupportingFacts from './SupportingFacts.jsx'

// canAdjudicate är true när alla aktörer har lagt sina handlingar i draget.
// capabilities är aktörens förmågekort, både använda och oanvända.
// cardEffect är händelsekortens sammanlagda effekt för aktören i draget.
// moves är förflyttningarna som följde av handlingen.
// moving finns bara i det aktuella draget: markörerna som kan flyttas, se MoveToken.
// facts är alla fakta i scenariot. onAddFact och onRevokeFact finns bara i det aktuella draget.
// indicators är scenariots indikatorer. onChangeIndicator finns bara i det aktuella draget.
// suggestionsFor(actionId) ger förslag på fakta när handlingen fick en indikator att byta nivå.
// Utan onUpdate och onAddInsight går kortet bara att läsa (i efterhandsanalysen).
function ActionCard({
  action,
  canAdjudicate = false,
  capabilities,
  cardEffect = 0,
  moves = [],
  moving,
  places,
  facts,
  onAddFact,
  onRevokeFact,
  indicators,
  onChangeIndicator,
  onDeleteIndicatorChange,
  suggestionsFor,
  onUpdate,
  onAdjudicate,
  onAddInsight,
  onDeleteCounter,
}) {
  const [editing, setEditing] = useState(false)
  const adjudicated = action.roll !== null
  const [wasAdjudicated] = useState(adjudicated) // läget när kortet först visades
  const [settled, setSettled] = useState(adjudicated) // false medan tärningarna rullar

  async function handleSave(fields) {
    const saved = await onUpdate(action.id, fields)
    if (saved) setEditing(false)
    return saved
  }

  if (editing) {
    return (
      <ActionForm
        action={action}
        places={places}
        facts={facts.filter((fact) => fact.revoked_turn === null)}
        onSave={handleSave}
        onCancel={() => setEditing(false)}
      />
    )
  }

  // Värdet 0 är en gammal förmåga, som redan finns med i uträkningen.
  const usedCards = action.capabilities
    .filter((used) => used.value > 0)
    .map((used) => ({ ...capabilities.find((card) => card.id === used.id), ...used }))

  const details = [
    ['Önskat resultat', action.desired_result],
    ['Argument för', action.pro_arguments],
  ]

  return (
    <article className="space-y-3 border border-line bg-night/80 p-3">
      <p className="text-lg leading-snug whitespace-pre-line">{action.description}</p>
      {details.map(
        ([label, text]) =>
          text && (
            <div key={label}>
              <h4 className="font-mono text-sm text-accent">{label}</h4>
              <p className="whitespace-pre-line">{text}</p>
            </div>
          ),
      )}
      <SupportingFacts
        facts={facts.filter((fact) => action.supporting_fact_ids.includes(fact.id))}
        showHint={!adjudicated && Boolean(onUpdate)}
      />
      <CounterArguments
        text={action.counter_arguments}
        onSave={
          onUpdate && canAdjudicate && !adjudicated
            ? (text) => onUpdate(action.id, { counter_arguments: text })
            : undefined
        }
      />
      <PlayerCounters
        counters={action.player_counters}
        onDelete={adjudicated ? undefined : onDeleteCounter}
      />
      {!adjudicated && !onUpdate && <p className="text-sm text-muted">Inte avgjord än.</p>}
      {!adjudicated && onUpdate && (
        <Button secondary onClick={() => setEditing(true)}>
          Redigera
        </Button>
      )}
      {!adjudicated && canAdjudicate && (
        <AdjudicateForm
          actionId={action.id}
          hand={capabilities.filter((card) => card.in_hand && card.uses_left !== 0)}
          wishedIds={action.chosen_capability_ids}
          cardEffect={cardEffect}
          onAdjudicate={(strong) => onAdjudicate(action.id, strong)}
        />
      )}
      {adjudicated && (
        <>
          {usedCards.length > 0 && (
            <div>
              <h4 className="mb-1 font-mono text-sm text-accent">Använda förmågekort</h4>
              <div className="flex flex-wrap gap-2">
                {usedCards.map((card) => (
                  <CapabilityChip key={card.id} card={card} showValue />
                ))}
              </div>
            </div>
          )}
          <Outcome action={action} animate={!wasAdjudicated} onSettled={setSettled} />
          <Narrative
            actionId={action.id}
            narrative={action.narrative}
            onSave={onUpdate && ((narrative) => onUpdate(action.id, { narrative }))}
          />
          {/* Visas först när tärningarna har stannat, annars avslöjar fältet utfallet. */}
          {action.success && settled && (
            <FactResult
              actionId={action.id}
              facts={facts}
              onAdd={onAddFact}
              onRevoke={onRevokeFact}
            />
          )}
          {settled && (
            <IndicatorImpact
              actionId={action.id}
              indicators={indicators}
              onChange={onChangeIndicator}
              onDelete={onDeleteIndicatorChange}
            />
          )}
          {settled && suggestionsFor?.(action.id)}
          <MoveList title="Förflyttning" moves={moves} />
          {moving?.options.length > 0 && (
            <MoveToken
              options={moving.options}
              picked={
                moving.selection?.actionId === action.id
                  ? moving.options.find((option) => option.id === moving.selection.tokenId)
                  : undefined
              }
              onPick={(tokenId) => moving.onSelect({ tokenId, actionId: action.id })}
              onCancel={() => moving.onSelect(null)}
            />
          )}
        </>
      )}
      {onAddInsight && (
        <div className="relative">
          <InsightButton actionId={action.id} onAdd={onAddInsight} />
        </div>
      )}
    </article>
  )
}

export default ActionCard
