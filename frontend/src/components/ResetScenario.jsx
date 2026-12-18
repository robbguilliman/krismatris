import { useState } from 'react'
import Button from './Button.jsx'

// Nollställning går inte att ångra, så den kräver ett andra klick.
function ResetScenario({ onReset }) {
  const [asking, setAsking] = useState(false)

  if (!asking) {
    return (
      <Button secondary onClick={() => setAsking(true)}>
        Nollställ scenariot
      </Button>
    )
  }

  async function handleReset() {
    await onReset()
    setAsking(false)
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <p className="text-sm">
        Alla handlingar, nya fakta, insikter och slutsatser tas bort. Indikatorerna får tillbaka
        sina startvärden, och dolda mål döljs igen. Spelledarens anteckningar finns kvar. Det går
        inte att ångra.
      </p>
      <Button secondary onClick={handleReset}>
        Ja, nollställ
      </Button>
      <Button secondary onClick={() => setAsking(false)}>
        Avbryt
      </Button>
    </div>
  )
}

export default ResetScenario
