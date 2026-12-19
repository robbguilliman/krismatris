import { useState } from 'react'
import {
  createCounter,
  createOwnAction,
  deleteOwnCounter,
  getPlayerScenario,
  updateOwnAction,
} from '../api.js'
import ActionForm from '../components/ActionForm.jsx'
import Background from '../components/Background.jsx'
import CapabilityHand from '../components/CapabilityHand.jsx'
import EventCard from '../components/EventCard.jsx'
import FactList from '../components/FactList.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import GoalResult from '../components/GoalResult.jsx'
import HowToPlay from '../components/HowToPlay.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Map from '../components/Map.jsx'
import MissingRun from '../components/MissingRun.jsx'
import OwnMap from '../components/OwnMap.jsx'
import OtherActor from '../components/OtherActor.jsx'
import OwnAction from '../components/OwnAction.jsx'
import Question from '../components/Question.jsx'
import SecretGoal from '../components/SecretGoal.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import { isRevealed, phaseOf } from '../components/turnPhase.js'
import { zoneAt } from '../components/zoneAt.js'
import { withLabels } from '../components/moveLabels.js'
import { ModeContext } from '../features.js'
import { usePolledScenario } from '../usePolledScenario.js'

// På en smal skärm löses kolumnerna upp (contents) och order-* ger ordningen.
const COLUMN = 'min-w-0 max-lg:contents lg:flex lg:flex-col lg:gap-6'

// Spelarens egen skärm. Servern skickar bara det som spelaren får se.
function PlayerGame({ actorId, scenarioId }) {
  const { scenario, news, error, gone, refresh } = usePolledScenario(
    scenarioId,
    getPlayerScenario,
  )
  // Var något gick fel när det sparades: { place: 'action' eller 'counter', text }.
  const [saveError, setSaveError] = useState(null)

  // Sparar, visar det nya läget direkt och svarar om det gick bra.
  async function save(place, change) {
    setSaveError(null)
    try {
      await change()
      await refresh()
      return true
    } catch (err) {
      setSaveError({ place, text: err.message })
      await refresh() // läget kan ha ändrats, till exempel om handlingen nyss avslöjades
      return false
    }
  }

  if (gone) return <MissingRun />
  if (!scenario) {
    return (
      <p className={error ? 'text-red-400' : 'text-muted'}>{error?.message ?? 'Hämtar läget'}</p>
    )
  }

  const turn = scenario.current_turn
  const me = scenario.actors.find((actor) => actor.id === actorId)
  const others = scenario.actors.filter((actor) => actor.id !== actorId)
  const turnActions = scenario.actions.filter((action) => action.turn === turn)
  const actionsOf = (actor) => turnActions.filter((action) => action.actor_id === actor.id)
  const revealed = isRevealed(scenario)
  const ownActions = actionsOf(me)
  const places = scenario.tokens
    .filter((token) => token.actor_id === actorId)
    .map((token) => ({ ...token, zone: zoneAt(scenario.zones, token) }))
  const turnCards = scenario.cards.filter((card) => card.drawn_turn === turn)

  const turnEvents = scenario.events.filter((event) => event.turn === turn)

  const errorAt = (place) =>
    saveError?.place === place && (
      <p role="alert" className="mt-3 text-red-400">
        {saveError.text}
      </p>
    )

  return (
    <ModeContext value={scenario.mode}>
      <main className="space-y-6" style={{ '--actor': me.color }}>
        <HowToPlay forPlayer startOpen={scenario.actions.length === 0} mode={scenario.mode} />

        <header className="actor-surface flex flex-wrap items-center justify-between gap-x-8 gap-y-2 px-6 py-4">
          <div className="min-w-0">
            <p className="font-mono text-sm tracking-widest text-accent uppercase">Du spelar</p>
            <h1 className="font-mono text-3xl font-bold wrap-anywhere">{me.name}</h1>
            {me.goal && <p className="text-muted">{me.goal}</p>}
          </div>
          <p className="font-mono text-3xl font-bold text-accent">DRAG {turn}</p>
          {error && (
            <p className="basis-full text-sm text-muted">
              Ingen kontakt med servern. Visar det senaste läget.
            </p>
          )}
        </header>

        {scenario.question && (
          <Question text={scenario.question}>
            {scenario.background && <Background text={scenario.background} />}
          </Question>
        )}

        <Feature name="turn_steps">
          <SectionTitle>Steg i draget</SectionTitle>
        </Feature>
        <TurnStepper phase={phaseOf(scenario)} />

        <div className="flex flex-col gap-6 lg:grid lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start">
          <div className={COLUMN}>
            <section className="max-lg:order-1">
              <SectionTitle>Mitt drag</SectionTitle>
              <div className="panel space-y-6 p-4">
                {ownActions.map((action) => (
                  <OwnAction
                    key={action.id}
                    action={action}
                    revealed={revealed}
                    animate={news.includes(`action-${action.id}`)}
                    places={places}
                    facts={scenario.facts}
                    cards={me.capabilities}
                    onSave={(id, fields) => save('action', () => updateOwnAction(id, fields))}
                  />
                ))}
                {ownActions.length === 0 && revealed && (
                  <p>
                    Spelledaren har avslöjat handlingarna utan din. Be spelledaren om du vill lägga
                    till en.
                  </p>
                )}
                {ownActions.length === 0 && !revealed && (
                  <ActionForm
                    key={turn} // nytt drag ger ett tomt formulär
                    places={places}
                    facts={scenario.facts.filter((fact) => fact.revoked_turn === null)}
                    hand={me.capabilities.filter((card) => card.in_hand && card.uses_left !== 0)}
                    submitLabel="Lämna in handlingen"
                    onSave={(fields) =>
                      save('action', () =>
                        createOwnAction(scenarioId, { actor_id: actorId, ...fields }),
                      )
                    }
                  />
                )}
                {errorAt('action')}
              </div>
            </section>

            <section className="max-lg:order-4">
              <SectionTitle>De andras handlingar</SectionTitle>
              {!revealed && (
                <p className="mb-3 text-muted">Visas när spelledaren avslöjar dem.</p>
              )}
              {errorAt('counter')}
              <div className="space-y-4">
                {others.map((actor) => (
                  <OtherActor
                    key={actor.id}
                    actor={actor}
                    actions={actionsOf(actor)}
                    facts={scenario.facts}
                    revealed={revealed}
                    news={news}
                    ownActorId={actorId}
                    onAddCounter={(id, text) => save('counter', () => createCounter(id, text))}
                    onDeleteCounter={(id) => save('counter', () => deleteOwnCounter(id))}
                  />
                ))}
              </div>
            </section>
          </div>

          <div className={COLUMN}>
            <section className="max-lg:order-2">
              <SectionTitle>Mitt dolda mål</SectionTitle>
              {!me.secret_goal && <p className="text-muted">Du har inget dolt mål.</p>}
              {me.secret_goal && !scenario.goals_revealed && <SecretGoal goal={me.secret_goal} />}
              {me.secret_goal && scenario.goals_revealed && <GoalResult actor={me} />}
            </section>

            {me.capabilities.length > 0 && (
              <section className="max-lg:order-2">
                <SectionTitle>Mina förmågekort</SectionTitle>
                <CapabilityHand cards={me.capabilities} showUses />
              </section>
            )}

            {turnEvents.length > 0 && (
              <section className="max-lg:order-1">
                <SectionTitle>Nytt i draget</SectionTitle>
                <GmEvents events={turnEvents} />
              </section>
            )}

            {turnCards.length > 0 && (
              <section className="space-y-4 max-lg:order-3">
                <SectionTitle>Händelsekort</SectionTitle>
                {turnCards.map((card) => (
                  <EventCard
                    key={card.id}
                    card={card}
                    actors={scenario.actors}
                    animate={news.includes(`card-${card.id}`)}
                  />
                ))}
              </section>
            )}

            <Feature name="facts">
              <section className="max-lg:order-3">
                <SectionTitle>Läget</SectionTitle>
                <div className="panel p-5">
                  <FactList facts={scenario.facts} turn={turn} />
                </div>
              </section>
            </Feature>

            {scenario.indicators.length > 0 && (
              <div className="max-lg:order-3">
                <IndicatorMeters indicators={scenario.indicators} turn={turn} />
              </div>
            )}

            {!scenario.has_map && scenario.zones.length > 0 && (
              <div className="max-lg:order-5">
                <OwnMap zones={scenario.zones} />
              </div>
            )}

            {scenario.has_map && (
              <section className="max-lg:order-5">
                <SectionTitle>Karta</SectionTitle>
                <Map
                  tokens={scenario.tokens}
                  actors={scenario.actors}
                  zones={scenario.zones}
                  mapTemplate={scenario.map_template}
                  zoneHelp
                  ownActorId={actorId}
                />
                {places.length > 0 && (
                  <p className="mt-2 text-sm text-muted">
                    Dina markörer har vit ram.
                    {places.some((place) => !place.confirmed) &&
                      ' Är ramen streckad är markören dold för de andra.'}
                  </p>
                )}
              </section>
            )}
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
          />
        </Feature>
      </main>
    </ModeContext>
  )
}

export default PlayerGame
