import { useEffect, useState } from 'react'
import {
  adjudicateAction,
  createAction,
  createActor,
  drawCard,
  getScenario,
  nextTurn,
  updateAction,
  updateToken,
} from '../api.js'
import ActorColumn from '../components/ActorColumn.jsx'
import ActorForm from '../components/ActorForm.jsx'
import EventDeck from '../components/EventDeck.jsx'
import Map from '../components/Map.jsx'
import SituationBar from '../components/SituationBar.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStatus from '../components/TurnStatus.jsx'
import SectionTitle from '../components/SectionTitle.jsx'

const MIN_ACTORS = 2
const MAX_ACTORS = 4

function ScenarioView({ scenarioId }) {
  const [scenario, setScenario] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)

  useEffect(() => {
    getScenario(scenarioId)
      .then(setScenario)
      .catch((err) => setError(err.message))
  }, [scenarioId])

  // Gör en ändring och hämtar sedan scenariot på nytt, så att vyn visar det som är sparat.
  async function runAndReload(change) {
    setError(null)
    try {
      await change()
      setScenario(await getScenario(scenarioId))
      return true
    } catch (err) {
      setError(err.message)
      return false
    }
  }

  if (!scenario) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar scenario'}</p>
  }

  const turnActions = scenario.actions.filter((action) => action.turn === scenario.current_turn)
  const pastActions = scenario.actions.filter((action) => action.turn < scenario.current_turn)
  const turnOpen = turnActions.every((action) => action.roll === null)
  const canAdjudicate =
    scenario.actors.length >= MIN_ACTORS &&
    scenario.actors.every((actor) => turnActions.some((action) => action.actor_id === actor.id))

  const turnCards = scenario.cards.filter((card) => card.drawn_turn === scenario.current_turn)
  const hasCards = scenario.cards.length > 0 || scenario.cards_left > 0
  const hasMap = scenario.tokens.length > 0

  const handleUpdateAction = (id, changes) => runAndReload(() => updateAction(id, changes))

  return (
    <main className="space-y-8">
      <SituationBar
        label={`DRAG ${scenario.current_turn}`}
        scenario={scenario}
        footer={
          hasCards && (
            <EventDeck
              cards={turnCards}
              actors={scenario.actors}
              turnOpen={turnOpen}
              cardsLeft={scenario.cards_left}
              onDraw={() => runAndReload(() => drawCard(scenarioId))}
            />
          )
        }
      >
        <a
          href={`#/scenarios/${scenarioId}/report`}
          className="font-mono text-sm text-accent underline underline-offset-4"
        >
          Visa efterhandsanalys (AAR)
        </a>
      </SituationBar>

      {error && <p className="text-red-400">{error}</p>}

      {/* Med karta: kartan till vänster och spelet till höger. Utan karta: hela bredden. */}
      <div
        className={hasMap ? 'grid items-start gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]' : ''}
      >
        {hasMap && (
          <section className="lg:sticky lg:top-6">
            <SectionTitle>Karta</SectionTitle>
            <Map
              tokens={scenario.tokens}
              actors={scenario.actors}
              onMoveToken={(id, position) => runAndReload(() => updateToken(id, position))}
            />
          </section>
        )}

        <div className="space-y-8">
          <section className="@container">
            <SectionTitle>Aktörer</SectionTitle>
            {scenario.actors.length === 0 && (
              <p className="text-muted">Inga aktörer än. Det behövs minst två.</p>
            )}
            <div className="grid items-start gap-4 @xl:grid-cols-2 @5xl:grid-cols-4">
              {scenario.actors.map((actor) => (
                <ActorColumn
                  key={`${actor.id}-${scenario.current_turn}`} // nytt drag ger tomma formulär
                  actor={actor}
                  actions={turnActions.filter((action) => action.actor_id === actor.id)}
                  cards={turnCards}
                  turnOpen={turnOpen}
                  canAdjudicate={canAdjudicate}
                  onCreateAction={(action) => runAndReload(() => createAction(scenarioId, action))}
                  onUpdateAction={handleUpdateAction}
                  onAdjudicate={(id, strong) => runAndReload(() => adjudicateAction(id, strong))}
                />
              ))}
            </div>
          </section>

          <TurnStatus
            actors={scenario.actors}
            turnActions={turnActions}
            onNextTurn={() => runAndReload(() => nextTurn(scenarioId))}
          />

          <Timeline
            actors={scenario.actors}
            actions={pastActions}
            cards={scenario.cards}
            onUpdateAction={handleUpdateAction}
          />

          {scenario.actors.length < MAX_ACTORS && turnOpen && (
            <ActorForm
              usedColors={scenario.actors.map((actor) => actor.color)}
              onAdd={(actor) => runAndReload(() => createActor(scenarioId, actor))}
            />
          )}
        </div>
      </div>
    </main>
  )
}

export default ScenarioView
