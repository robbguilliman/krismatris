import { useEffect, useRef, useState } from 'react' // agy: useState/useRef för förstorad karta
import { getProjectorScenario } from '../api.js'
import Button from '../components/Button.jsx' // agy
import DecisionTimer from '../components/DecisionTimer.jsx' // agy: mjuk beslutstimer
import EventCard from '../components/EventCard.jsx'
import FactList from '../components/FactList.jsx'
import Feature from '../components/Feature.jsx'
import GameOver from '../components/GameOver.jsx'
import GmEvents from '../components/GmEvents.jsx'
import GoalResult from '../components/GoalResult.jsx'
import InterventionNote from '../components/InterventionNote.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import ProjectorAction from '../components/ProjectorAction.jsx'
import ProjectorSound from '../components/ProjectorSound.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SituationBar from '../components/SituationBar.jsx'
import StatusLamp from '../components/StatusLamp.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import { countReady, isRevealed, phaseOf } from '../components/turnPhase.js'
import { ModeContext } from '../features.js'
import { useRoomSound } from '../components/roomSound.js'
import { PROJECTOR } from '../components/soundSettings.js'
import { withLabels } from '../components/moveLabels.js'
import {
  openPresentationChannel,
  PRESENTATION_RETURN_KEY,
} from '../components/presentationChannel.js'
import { usePolledScenario } from '../usePolledScenario.js'

// Det gemensamma läget för den delade skärmen. Bara läsning: spelledaren styr allt i sin vy.
function Projector({ scenarioId }) {
  const { scenario, news, error, gone } = usePolledScenario(scenarioId, getProjectorScenario)
  const [bigMap, setBigMap] = useState(false) // agy: förstorad karta i helskärm på projektorn
  const [imageRatio, setImageRatio] = useState(1.25) // agy: egen kartbilds bredd/höjd-förhållande
  const closeBigMapRef = useRef(null)
  useRoomSound(scenario, PROJECTOR)

  useEffect(() => {
    document.documentElement.classList.add('projector') // större text, se index.css
    return () => document.documentElement.classList.remove('projector')
  }, [])

  // Lyssna efter "Presentera" från spelledarens fönster så bildspelet öppnas direkt här på projektorn.
  useEffect(() => {
    const channel = openPresentationChannel()
    if (!channel) return undefined
    let handoff = false
    channel.onmessage = (event) => {
      const msg = event.data
      if (!msg || String(msg.scenarioId) !== String(scenarioId)) return
      if (msg.type === 'ping') {
        channel.postMessage({ type: 'pong', scenarioId })
      } else if (msg.type === 'present' && msg.include) {
        handoff = true
        channel.postMessage({ type: 'ack', scenarioId })
        sessionStorage.setItem(PRESENTATION_RETURN_KEY, 'projector')
        window.location.hash = `#/scenarios/${scenarioId}/presentation/${msg.include}`
      }
    }
    channel.postMessage({ type: 'pong', scenarioId })
    return () => {
      if (!handoff) channel.postMessage({ type: 'bye', scenarioId })
      channel.close()
    }
  }, [scenarioId])

  // agy: stäng förstorad karta med Escape och flytta fokus in i dialogen
  useEffect(() => {
    if (!bigMap) return
    closeBigMapRef.current?.focus()
    const onKey = (event) => event.key === 'Escape' && setBigMap(false)
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [bigMap])

  // Ett nytt drag börjar med läget, överst på sidan. Samma sak när spelet är slut.
  const turn = scenario?.current_turn
  const finished = scenario?.status === 'finished'
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [turn, finished])

  if (gone) return <MissingRun />
  if (!scenario) {
    return (
      <p className={`p-6 ${error ? 'text-red-400' : 'text-muted'}`}>{error?.message ?? 'Hämtar läget'}</p>
    )
  }

  const hasMap = scenario.has_map
  const turnActions = scenario.actions.filter((action) => action.turn === turn)
  const readyCount = countReady(scenario.actors, turnActions)
  const turnCards = scenario.cards.filter((card) => card.drawn_turn === turn)
  const interventions = scenario.interventions.filter((item) => item.turn === turn)

  return (
    <ModeContext value={scenario.mode}>
      <main className="space-y-6 p-6 pb-24 text-ink">
        <SituationBar
          label={`DRAG ${turn}`}
          turnLabel={scenario.turn_labels?.[String(turn)]}
          scenario={scenario}
          foldBackground
        >
          <div className="flex flex-wrap items-center gap-3">
            {!finished && <DecisionTimer scenario={scenario} />}
            {error && (
              <p className="text-sm text-muted">Ingen kontakt med servern. Visar det senaste läget.</p>
            )}
          </div>
        </SituationBar>

        {finished ? <GameOver scenario={scenario} /> : <TurnStepper phase={phaseOf(scenario)} />}

        <div
          className={`grid items-start gap-6 ${
            hasMap ? 'lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]' : ''
          }`}
        >
          <div className="space-y-6 empty:hidden">
            <Feature name="facts">
              <section aria-label="Fakta">
                <SectionTitle>Fakta</SectionTitle>
                <FactList facts={scenario.facts} turn={turn} />
              </section>
            </Feature>
            <GmEvents events={scenario.events.filter((event) => event.turn === turn)} />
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
                {/* agy: Förstora-knapp bredvid rubriken för tydlig kartvisning på projektorn */}
                <div className="mb-4 flex items-center gap-3">
                  <h2 className="flex flex-1 items-center gap-3 font-mono text-xl font-bold tracking-widest uppercase">
                    <span className="h-5 w-1.5 bg-accent" />
                    Karta
                    <span className="h-px flex-1 bg-line" />
                  </h2>
                  <Button secondary type="button" onClick={() => setBigMap(true)}>
                    Förstora
                  </Button>
                </div>
                {!bigMap && (
                  <Map
                    tokens={scenario.tokens}
                    annotations={scenario.annotations}
                    actors={scenario.actors}
                    zones={scenario.zones}
                    mapTemplate={scenario.map_template}
                    mapImageId={scenario.map_image_id}
                    mapOverlay={scenario.map_overlay}
                    hideAnnotationToggle
                  />
                )}
              </section>
            )}
          </div>

          <div className="space-y-6">
            <Feature name="indicators">
              <IndicatorMeters indicators={scenario.indicators} turn={turn} plain />
            </Feature>
            <section className="@container">
              <SectionTitle>Aktörer</SectionTitle>
              {interventions.some((item) => item.action_id === null) && (
                <div className="mb-4">
                  <InterventionNote />
                </div>
              )}
              {/* Utan stegraden står samma sak redan överst. */}
              {!isRevealed(scenario) && !finished && (
                <Feature name="turn_steps">
                  <p className="mb-4 font-mono text-xl font-bold text-accent" aria-live="polite">
                    {readyCount < scenario.actors.length || readyCount === 0
                      ? `Väntar på handlingar (${readyCount} av ${scenario.actors.length})`
                      : 'Alla har lämnat in. Snart visas handlingarna.'}
                  </p>
                </Feature>
              )}
              <div className="grid items-start gap-4 @[26rem]:grid-cols-2 @7xl:grid-cols-4">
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
                      {actor.gm_controlled && (
                        <p className="text-sm text-accent">Styrs av spelledaren</p>
                      )}
                      <p className="mt-1 text-sm text-muted">{actor.goal}</p>
                      {/* null tills spelledaren har avslöjat målen */}
                      {actor.secret_goal && <GoalResult actor={actor} />}
                      <div className="mt-4 space-y-4">
                        {actions.map((action) => (
                          <ProjectorAction
                            key={`${turn}-${action.id}`}
                            action={action}
                            actors={scenario.actors}
                            turnActions={turnActions}
                            revealed={isRevealed(scenario) || action.success !== null}
                            facts={scenario.facts}
                            animate={news.includes(`action-${action.id}`)}
                            intervened={interventions.some((item) => item.action_id === action.id)}
                            follow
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

        <Feature name="public_timeline">
          <Timeline
            actors={scenario.actors}
            actions={scenario.actions.filter((action) => action.turn < turn)}
            cards={scenario.cards}
            events={scenario.events.filter((event) => event.turn < turn)}
            moves={withLabels(scenario.moves, scenario.tokens)}
            facts={scenario.facts}
            indicators={scenario.indicators}
            turnLabels={scenario.turn_labels}
          />
        </Feature>
        <ProjectorSound />
        {/* agy: förstorad karta över projektorskärmen, stängs med Förminska, klick utanför eller Esc */}
        {hasMap && bigMap && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Förstorad karta"
            onClick={(event) => event.target === event.currentTarget && setBigMap(false)}
            className="fixed inset-0 z-30 flex flex-col bg-night/95 p-6"
          >
            <div className="mb-4 flex items-center justify-between gap-4">
              <h2 className="flex flex-1 items-center gap-3 font-mono text-xl font-bold tracking-widest uppercase">
                <span className="h-5 w-1.5 bg-accent" />
                Karta
                <span className="h-px flex-1 bg-line" />
              </h2>
              <Button ref={closeBigMapRef} secondary type="button" onClick={() => setBigMap(false)}>
                Förminska
              </Button>
            </div>
            <div
              onClick={(event) => event.target === event.currentTarget && setBigMap(false)}
              className="flex min-h-0 flex-1 items-center justify-center"
            >
              <div
                className="w-full"
                style={{
                  maxWidth: `min(95vw, calc((100dvh - 6rem) * ${scenario.map_image_id ? imageRatio : 1.25}))`,
                }}
              >
                <Map
                  tokens={scenario.tokens}
                  annotations={scenario.annotations}
                  actors={scenario.actors}
                  zones={scenario.zones}
                  mapTemplate={scenario.map_template}
                  mapImageId={scenario.map_image_id}
                  mapOverlay={scenario.map_overlay}
                  onImageRatio={setImageRatio}
                  hideAnnotationToggle
                />
              </div>
            </div>
          </div>
        )}
      </main>
    </ModeContext>
  )
}

export default Projector
