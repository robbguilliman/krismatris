import { useState } from 'react'
import Button from './Button.jsx'
import Popover from './Popover.jsx'
import { kindLabel } from './insightKinds.js'

// Antal insikter i draget. Klick visar listan. actorNameOf(id) ger namnet på handlingens aktör.
function InsightCounter({ insights, actorNameOf, onDelete }) {
  const [open, setOpen] = useState(false)

  return (
    <Popover
      align="right"
      open={open}
      onOpenChange={setOpen}
      // Fast bredd, så att raden ligger still när antalet ändras.
      label={
        <span className="min-w-24 text-center">
          {insights.length} {insights.length === 1 ? 'insikt' : 'insikter'}
        </span>
      }
    >
      {insights.length === 0 && <p className="text-muted">Inga insikter i det här draget än.</p>}
      <ul className="max-h-80 space-y-3 overflow-y-auto">
        {insights.map((insight) => (
          <li key={insight.id} className="flex items-start justify-between gap-3">
            <div className="min-w-0 wrap-anywhere">
              <p className="font-mono text-sm text-accent">
                {kindLabel(insight.kind)}
                {insight.action_id && ` · ${actorNameOf(insight.action_id)}`}
              </p>
              <p>{insight.text}</p>
            </div>
            <Button secondary type="button" onClick={() => onDelete(insight.id)}>
              Ta bort
            </Button>
          </li>
        ))}
      </ul>
    </Popover>
  )
}

export default InsightCounter
