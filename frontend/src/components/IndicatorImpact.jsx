import IndicatorChangeForm from './IndicatorChangeForm.jsx'
import IndicatorChangeList from './IndicatorChangeList.jsx'

// Hur en avgjord handling påverkade indikatorerna. Även ett misslyckande kan påverka.
// Utan onChange går det bara att läsa (i tidslinjen och efterhandsanalysen).
function IndicatorImpact({ actionId, indicators, onChange, onDelete }) {
  const belongs = (change) => change.action_id === actionId
  const hasChanges = indicators.some((indicator) => indicator.changes.some(belongs))

  if (indicators.length === 0 || (!onChange && !hasChanges)) return null

  return (
    <div className="space-y-2">
      <h4 className="font-mono text-sm text-accent">Påverkan på läget</h4>
      <IndicatorChangeList indicators={indicators} filter={belongs} onDelete={onDelete} />
      {onChange && (
        <IndicatorChangeForm
          indicators={indicators}
          onSave={(id, change) => onChange(id, { ...change, action_id: actionId })}
        />
      )}
    </div>
  )
}

export default IndicatorImpact
