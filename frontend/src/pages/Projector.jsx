import { useEffect, useState } from 'react'
import { getProjectorScenario, getRevision } from '../api.js'
import EventCard from '../components/EventCard.jsx'
import GoalResult from '../components/GoalResult.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Map from '../components/Map.jsx'
import ProjectorAction from '../components/ProjectorAction.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SituationBar from '../components/SituationBar.jsx'
import StatusLamp from '../components/StatusLamp.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import { phaseOf } from '../components/turnPhase.js'

const POLL_TIME = 3000 // millisekunder

// Handlingar som har avgjorts och kort som har dragits sedan förra hämtningen.
function findNews(before, after) {
  const wasDecided = (id) => before.actions.some((old) => old.id === id && old.roll !== null)
  const wasDrawn = (id) => before.cards.some((old) => old.id === id)
  return [
    ...after.actions
      .filter(({ id, roll }) => roll !== null && !wasDecided(id))
      .map(({ id }) => `action-${id}`),
    ...after.cards.filter(({ id }) => !wasDrawn(id)).map(({ id }) => `card-${id}`),
  ]
}

// Det gemensamma läget för den delade skärmen. Bara läsning: spelledaren styr allt i sin vy.
function Projector({ scenarioId }) {
  // news är det som hände medan sidan var öppen. Bara det animeras, inte allt efter F5.
  const [{ scenario, news }, setShown] = useState({ scenario: null, news: [] })
  const [error, setError] = useState(null)

  useEffect(() => {
    document.documentElement.classList.add('projector') // större text, se index.css
    return () => document.documentElement.classList.remove('projector')
  }, [])

  // Frågar efter revision var tredje sekund och hämtar allt bara när den har ändrats.
  useEffect(() => {
    let timer
    let stopped = false
    let current = null

    async function poll() {
      try {
        const { revision } = await getRevision(scenarioId)
        if (revision !== current?.revision) {
          const next = await getProjectorScenario(scenarioId)
          const fresh = current ? findNews(current, next) : []
          current = next
          if (!stopped) setShown((old) => ({ scenario: next, news: [...old.news, ...fresh] }))
        }
        if (!stopped) setError(null)
      } catch (err) {
        if (!stopped) setError(err.message)
      }
      if (!stopped) timer = setTimeout(poll, POLL_TIME)
    }

    poll()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [scenarioId])

  // Ett nytt drag börjar med läget, överst på sidan.
  const turn = scenario?.current_turn
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [turn])

  if (!scenario) {
    return (
      <p className={`p-6 ${error ? 'text-red-400' : 'text-muted'}`}>{error ?? 'Hämtar läget'}</p>
    )
  }

  const hasMap = scenario.tokens.length > 0
  const turnActions = scenario.actions.filter((action) => action.turn === turn)
  const turnCards = scenario.cards.filter((card) => card.drawn_turn === turn)
  const facts = scenario.facts
    .filter((fact) => fact.revoked_turn === null)
    .sort((a, b) => b.created_turn - a.created_turn || a.id - b.id)

  return (
    <main className="space-y-6 p-6 text-ink">
      {/* Bakgrunden utelämnas, så att läget får plats. */}
      <SituationBar label={`DRAG ${turn}`} scenario={{ ...scenario, background: '' }}>
        {error && (
          <p className="text-sm text-muted">Ingen kontakt med servern. Visar det senaste läget.</p>
        )}
      </SituationBar>

      <TurnStepper phase={phaseOf(scenario)} />

      <div
        className={`grid items-start gap-6 ${
          hasMap ? 'lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]' : ''
        }`}
      >
        <div className="space-y-6">
          <section aria-label="Läget">
            <SectionTitle>Läget</SectionTitle>
            {facts.length === 0 && <p className="text-muted">Inga fakta än.</p>}
            <ul className="space-y-1 text-lg">
              {facts.map((fact) => (
                <li key={fact.id} className="border-l-2 border-accent pl-3 wrap-anywhere">
                  {fact.created_turn === turn && (
                    <strong className="mr-2 bg-accent px-1.5 font-mono text-sm text-night">
                      NY
                    </strong>
                  )}
                  {fact.text}
                </li>
              ))}
            </ul>
          </section>
          {turnCards.map((card) => (
            <EventCard
              key={card.id}
              card={card}
              actors={scenario.actors}
              animate={news.includes(`card-${card.id}`)}
            />
          ))}
          {hasMap && (
            <section>
              <SectionTitle>Karta</SectionTitle>
              <Map tokens={scenario.tokens} actors={scenario.actors} />
            </section>
          )}
        </div>

        <div className="space-y-6">
          <IndicatorMeters indicators={scenario.indicators} turn={turn} />
          <section className="@container">
            <SectionTitle>Aktörer</SectionTitle>
            <div className="grid items-start gap-4 @xl:grid-cols-2 @7xl:grid-cols-4">
              {scenario.actors.map((actor) => {
                const actions = turnActions.filter((action) => action.actor_id === actor.id)
                return (
                  <section
                    key={actor.id}
                    className="actor-surface p-4"
                    style={{ '--actor': actor.color }}
                  >
                    <StatusLamp actions={actions} />
                    <h3 className="mt-2 font-mono text-xl font-bold">{actor.name}</h3>
                    <p className="mt-1 text-sm text-muted">{actor.goal}</p>
                    {/* null tills spelledaren har avslöjat målen */}
                    {actor.secret_goal && <GoalResult actor={actor} />}
                    <div className="mt-4 space-y-4">
                      {actions.map((action) => (
                        <ProjectorAction
                          key={`${turn}-${action.id}`}
                          action={action}
                          facts={scenario.facts}
                          animate={news.includes(`action-${action.id}`)}
                        />
                      ))}
                    </div>
                  </section>
                )
              })}
            </div>
          </section>
        </div>
      </div>
    </main>
  )
}

export default Projector
