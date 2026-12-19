import IndicatorSuggestion from './IndicatorSuggestion.jsx'
import { isClear, levelShift, suggestedFact } from './indicatorLevel.js'

// Förslag på fakta när en indikator har bytt nivå i draget. De visas där ändringen gjordes:
// på handlingskortet, eller under Indikatorer när actionId är null.
// doneIds är ändringar vars förslag redan är hanterade.
function LevelSuggestions({ scenario, actionId, doneIds, onDone, onAddFact, onRevokeFact }) {
  const validFacts = scenario.facts.filter((fact) => fact.revoked_turn === null)
  const olderFacts = validFacts.filter((fact) => fact.created_turn < scenario.current_turn)
  const isNeeded = (shift) =>
    (isClear(shift.now) && !validFacts.some((fact) => fact.text === suggestedFact(shift))) ||
    (isClear(shift.before) && olderFacts.length > 0)
  // Bara en lyckad handling får stå som källa till ett faktum, annars blir det spelledaren.
  const action = scenario.actions.find((item) => item.id === actionId)
  const sourceId = action?.success ? actionId : null

  return scenario.indicators
    .map((indicator) => levelShift(indicator, scenario.current_turn))
    .filter(
      (shift) =>
        shift &&
        shift.change.action_id === actionId &&
        !doneIds.includes(shift.change.id) &&
        isNeeded(shift),
    )
    .map((shift) => (
      <IndicatorSuggestion
        key={shift.change.id}
        shift={shift}
        facts={olderFacts}
        onAdd={(text) => onAddFact({ text, source_action_id: sourceId })}
        onRevoke={(id) => onRevokeFact(id, sourceId)}
        onDone={() => onDone(shift.change.id)}
      />
    ))
}

export default LevelSuggestions
