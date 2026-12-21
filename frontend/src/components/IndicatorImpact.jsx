import { useState } from 'react'
import FoldHeading from './FoldHeading.jsx'
import IndicatorChangeForm from './IndicatorChangeForm.jsx'
import IndicatorChangeList from './IndicatorChangeList.jsx'

// Hur en avgjord handling påverkade indikatorerna. Även ett misslyckande kan påverka.
// Formuläret är hopfällt tills man klickar på rubriken. Det som är sparat syns alltid.
// Utan onChange går det bara att läsa (i tidslinjen och efterhandsanalysen).
function IndicatorImpact({ actionId, indicators, onChange, onDelete }) {
  const [open, setOpen] = useState(false)
  const belongs = (change) => change.action_id === actionId
  const hasChanges = indicators.some((indicator) => indicator.changes.some(belongs))

  if (indicators.length === 0 || (!onChange && !hasChanges)) return null

  return (
    <div className="space-y-2">
      <FoldHeading open={open} onToggle={onChange && (() => setOpen(!open))}>
        Indikatorer – påverkan på läget
      </FoldHeading>
      <IndicatorChangeList indicators={indicators} filter={belongs} onDelete={onDelete} />
      {onChange && (
        <div hidden={!open}>
          <IndicatorChangeForm
            indicators={indicators}
            onSave={(id, change) => onChange(id, { ...change, action_id: actionId })}
          />
        </div>
      )}
    </div>
  )
}

export default IndicatorImpact
