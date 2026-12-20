import Button from './Button.jsx'
import SectionTitle from './SectionTitle.jsx'
import { hasPlayers } from './turnPhase.js'

// Frågan innan spelet avslutas. turnActions är handlingarna i aktuellt drag. decided är false när
// draget har börjat men inte är klart.
function FinishGame({ scenario, turnActions, decided, onFinish, onCancel }) {
  // Ett drag utan handlingar har inte spelats än.
  const lastTurn = turnActions.length > 0 ? scenario.current_turn : scenario.current_turn - 1
  const unfinished = turnActions.length > 0 && !decided

  return (
    <>
      <SectionTitle>Avsluta spelet</SectionTitle>
      {unfinished && (
        <p role="alert" className="border border-accent p-3 font-bold text-accent">
          Draget är inte avgjort. Avsluta ändå?
        </p>
      )}
      <p className="text-lg font-bold">
        {lastTurn > 0 ? `Avsluta spelet efter drag ${lastTurn}?` : 'Avsluta spelet innan ni har spelat?'}
      </p>
      <p>
        {hasPlayers(scenario)
          ? 'Spelarna får tre frågor på sin skärm, och sedan går ni igenom spelet tillsammans.'
          : 'Sedan går ni igenom spelet tillsammans.'}
      </p>
      <p className="text-sm text-muted">Allt sparas, och ni kan öppna omgången igen i Avslutningen.</p>
      <div className="flex flex-wrap items-center gap-4">
        <Button type="button" onClick={onFinish}>
          Ja, avsluta spelet
        </Button>
        <Button secondary type="button" onClick={onCancel}>
          Avbryt
        </Button>
      </div>
    </>
  )
}

export default FinishGame
