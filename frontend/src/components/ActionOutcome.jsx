import { useState } from 'react'
import CapabilityChip from './CapabilityChip.jsx'
import FactResult from './FactResult.jsx'
import Feature from './Feature.jsx'
import IndicatorImpact from './IndicatorImpact.jsx'
import MoveList from './MoveList.jsx'
import MoveToken from './MoveToken.jsx'
import Narrative from './Narrative.jsx'
import Outcome from './Outcome.jsx'
import ReasonButton from './ReasonButton.jsx'

// Den nedre delen av handlingskortet när handlingen är avgjord: slaget, berättelsen och följderna.
// animate är true när avgörandet gjordes medan kortet visades. Övriga värden: se ActionCard.
function ActionOutcome({
  action,
  animate,
  capabilities,
  moves,
  moving,
  facts,
  indicators,
  tools,
  onReopen,
}) {
  const [settled, setSettled] = useState(!animate) // false medan tärningarna rullar
  // Värdet 0 är en gammal förmåga, som redan finns med i uträkningen.
  const usedCards = action.capabilities
    .filter((used) => used.value > 0)
    .map((used) => ({ ...capabilities.find((card) => card.id === used.id), ...used }))

  return (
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
      <Outcome action={action} animate={animate} forGm={Boolean(tools.onUpdate)} onSettled={setSettled} />
      <Narrative
        actionId={action.id}
        narrative={action.narrative}
        onSave={tools.onUpdate && ((narrative) => tools.onUpdate(action.id, { narrative }))}
      />
      {/* Visas först när tärningarna har stannat, annars avslöjar fältet utfallet. */}
      {settled && (
        <Feature name="facts">
          <FactResult
            actionId={action.id}
            facts={facts}
            onAdd={tools.onAddFact}
            onRevoke={tools.onRevokeFact}
          />
        </Feature>
      )}
      {settled && (
        <Feature name="indicators">
          <IndicatorImpact
            actionId={action.id}
            indicators={indicators}
            onChange={tools.onChangeIndicator}
            onDelete={tools.onDeleteIndicatorChange}
          />
        </Feature>
      )}
      {settled && tools.suggestionsFor?.(action.id)}
      <MoveList title="Förflyttning" moves={moves} />
      <div className="flex flex-wrap items-start gap-3 empty:hidden">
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
            note="Slaget och utfallet tas bort och korten ges tillbaka. Skriven berättelse och flyttade markörer behålls."
            onConfirm={onReopen}
          />
        )}
      </div>
    </>
  )
}

export default ActionOutcome
