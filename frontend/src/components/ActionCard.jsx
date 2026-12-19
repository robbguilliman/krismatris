import { useState } from 'react'
import ActionForm from './ActionForm.jsx'
import AdjudicateForm from './AdjudicateForm.jsx'
import Button from './Button.jsx'
import CapabilityChip from './CapabilityChip.jsx'
import CounterArguments from './CounterArguments.jsx'
import Feature from './Feature.jsx'
import FactResult from './FactResult.jsx'
import IndicatorImpact from './IndicatorImpact.jsx'
import InsightButton from './InsightButton.jsx'
import MoveList from './MoveList.jsx'
import MoveToken from './MoveToken.jsx'
import Narrative from './Narrative.jsx'
import Outcome from './Outcome.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import ReasonButton from './ReasonButton.jsx'
import SupportingFacts from './SupportingFacts.jsx'

// canAdjudicate är true när dragets handlingar är avslöjade. Innan dess kan spelledaren avgöra
// ändå, med en motivering.
// onReopen(id, motivering) tar bort avgörandet. Den finns bara i det aktuella draget.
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
  onReopen,
  onAddInsight,
  onDeleteCounter,
}) {
  const [editing, setEditing] = useState(false)
  const [early, setEarly] = useState(false) // avgör innan handlingarna är avslöjade
  const adjudicated = action.success !== null
  const canEdit = Boolean(onUpdate) && !action.lapsed
  const [wasAdjudicated, setWasAdjudicated] = useState(adjudicated) // läget när kortet först visades
  const [settled, setSettled] = useState(adjudicated) // false medan tärningarna rullar

  async function handleSave(fields) {
    const saved = await onUpdate(action.id, fields)
    if (saved) setEditing(false)
    return saved
  }

  async function handleReopen(reason) {
    const reopened = await onReopen(action.id, reason)
    if (reopened) {
      setWasAdjudicated(false) // nästa slag ska rulla igen
      setSettled(false)
    }
    return reopened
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
        showHint={!adjudicated && canEdit}
      />
      <CounterArguments
        text={action.counter_arguments}
        onSave={
          canEdit && canAdjudicate && !adjudicated
            ? (text) => onUpdate(action.id, { counter_arguments: text })
            : undefined
        }
      />
      <PlayerCounters
        counters={action.player_counters}
        onDelete={adjudicated ? undefined : onDeleteCounter}
      />
      {action.lapsed && (
        <p>
          <span className="inline-block border-4 border-muted px-3 py-1 font-mono text-xl font-bold tracking-wider text-muted">
            UTGICK
          </span>
          <span className="mt-1 block text-sm text-muted">
            Draget avslutades innan handlingen avgjordes.
          </span>
        </p>
      )}
      {!adjudicated && !action.lapsed && !onUpdate && (
        <p className="text-sm text-muted">Inte avgjord än.</p>
      )}
      {!adjudicated && canEdit && (
        <Button secondary onClick={() => setEditing(true)}>
          Redigera
        </Button>
      )}
      {!adjudicated && onAdjudicate && !canAdjudicate && !early && (
        <Button secondary type="button" onClick={() => setEarly(true)}>
          Avgör ändå
        </Button>
      )}
      {!adjudicated && onAdjudicate && (canAdjudicate || early) && (
        <AdjudicateForm
          actionId={action.id}
          hand={capabilities.filter((card) => card.in_hand)}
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
          {settled && (
            <Feature name="facts">
              <FactResult
                actionId={action.id}
                facts={facts}
                onAdd={onAddFact}
                onRevoke={onRevokeFact}
              />
            </Feature>
          )}
          {settled && (
            <Feature name="indicators">
              <IndicatorImpact
                actionId={action.id}
                indicators={indicators}
                onChange={onChangeIndicator}
                onDelete={onDeleteIndicatorChange}
              />
            </Feature>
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
          {settled && onReopen && (
            <ReasonButton
              label="Återöppna avgörande"
              note="Slaget, utfallet och berättelsen tas bort, och korten ges tillbaka. Flyttade markörer står kvar."
              onConfirm={handleReopen}
            />
          )}
        </>
      )}
      {onAddInsight && (
        <Feature name="insights">
          <div className="relative">
            <InsightButton actionId={action.id} onAdd={onAddInsight} />
          </div>
        </Feature>
      )}
    </article>
  )
}

export default ActionCard
