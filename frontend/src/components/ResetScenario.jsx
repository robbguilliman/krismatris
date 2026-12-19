import { useState } from 'react'
import Button from './Button.jsx'
import Feature from './Feature.jsx'

// Nollställning går inte att ångra, så den kräver ett andra klick.
// backToBasic är true när omgången startades i grundläge och har bytt till fullt läge.
function ResetScenario({ backToBasic, onReset }) {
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
        Alla handlingar, ingrepp och slutsatser tas bort, och dolda mål döljs igen.{' '}
        <Feature name="facts">Nya fakta tas bort. </Feature>
        <Feature name="insights">Insikterna tas bort. </Feature>
        <Feature name="indicators">Indikatorerna får tillbaka sina startvärden. </Feature>
        {backToBasic && 'Omgången går tillbaka till grundläge. '}
        Spelledarens anteckningar finns kvar. Det går inte att ångra.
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
