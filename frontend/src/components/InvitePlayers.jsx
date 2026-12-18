import { useState } from 'react'
import InviteLinks from './InviteLinks.jsx'

// Hopfälld från början. Länkarna hämtas först när panelen öppnas.
function InvitePlayers({ scenarioId, actorCount }) {
  const [open, setOpen] = useState(false)

  return (
    <details className="panel px-6 py-4" onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="cursor-pointer font-mono text-lg font-bold text-accent">
        Bjud in spelare
      </summary>
      {/* key: en ny aktör ger en ny hämtning */}
      {open && <InviteLinks key={actorCount} scenarioId={scenarioId} />}
    </details>
  )
}

export default InvitePlayers
