import { useState } from 'react'
import Button from './Button.jsx'

// Aktörens dolda mål i spelledarvyn och spelarvyn. Stängt från början, så att ingen råkar visa det.
function SecretGoal({ goal }) {
  const [open, setOpen] = useState(false)

  return (
    <div className="mt-3 space-y-2">
      <Button secondary type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? 'Dölj dolt mål' : 'Visa dolt mål'}
      </Button>
      {open && <p className="border-l-2 border-accent pl-3">{goal}</p>}
    </div>
  )
}

export default SecretGoal
