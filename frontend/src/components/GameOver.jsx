import { hasPlayers } from './turnPhase.js'

// Visas på projektorn i stället för stegen när spelet är avslutat.
function GameOver({ scenario }) {
  const asks = hasPlayers(scenario) && !scenario.goals_revealed
  return (
    <section className="panel px-6 py-5" aria-live="polite">
      <p className="font-mono text-3xl font-bold text-accent">Spelet är slut.</p>
      {asks ? (
        <p className="mt-2 text-xl">Svara på frågorna på er egen skärm.</p>
      ) : (
        <p className="mt-2 text-xl text-muted">Efterhandsanalysen visas snart på projektorn.</p>
      )}
    </section>
  )
}

export default GameOver
