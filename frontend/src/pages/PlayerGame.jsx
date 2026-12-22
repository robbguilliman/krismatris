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
import Button from '../components/Button.jsx'
import CapabilityHand from '../components/CapabilityHand.jsx'
import DecisionTimer from '../components/DecisionTimer.jsx' // agy: mjuk beslutstimer
import EventCard from '../components/EventCard.jsx'
import FactList from '../components/FactList.jsx'
import Feature from '../components/Feature.jsx'
import GmEvents from '../components/GmEvents.jsx'
import GoalResult from '../components/GoalResult.jsx'
import HowToPlay from '../components/HowToPlay.jsx'
import IndicatorMeters from '../components/IndicatorMeters.jsx'
import Map from '../components/Map.jsx'
import MapModal from '../components/MapModal.jsx'
import MissingRun from '../components/MissingRun.jsx'
import OwnMap from '../components/OwnMap.jsx'
import OtherActor from '../components/OtherActor.jsx'
import OwnAction from '../components/OwnAction.jsx'
import ReflectionForm from '../components/ReflectionForm.jsx'
import SecretGoal from '../components/SecretGoal.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import SoundToggle from '../components/SoundToggle.jsx'
import TabBar from '../components/TabBar.jsx'
import Timeline from '../components/Timeline.jsx'
import TurnStepper from '../components/TurnStepper.jsx'
import UnsavedDraft from '../components/UnsavedDraft.jsx'
import { formatActionDraft } from '../components/draftText.js'
import { isRevealed, phaseOf, playerTask } from '../components/turnPhase.js'
import { playDrop } from '../components/sounds.js'
import { tabClass } from '../components/viewTabs.js'
import { zoneAt } from '../components/zoneAt.js'
import { withLabels } from '../components/moveLabels.js'
import { ModeContext } from '../features.js'
import { usePolledScenario } from '../usePolledScenario.js'

const QUIET = 0.4 // del av den vanliga volymen
// På en smal skärm löses kolumnerna upp (contents). Då visas en flik i taget, och order-* ger
// ordningen på fliken Nu.
const COLUMN = 'min-w-0 max-lg:contents lg:flex lg:flex-col lg:gap-6'

// Spelarens egen skärm (och lagmedlemmens läsvy när readOnly är true).
// Servern skickar bara det som aktören får se.
function PlayerGame({ actorId, scenarioId, readOnly = false }) {
  const { scenario, news, error, gone, refresh } = usePolledScenario(
    scenarioId,
    getPlayerScenario,
  )
  // Var något gick fel när det sparades: { place: 'action' eller 'counter', text }.
  const [saveError, setSaveError] = useState(null)
  const [actionDraft, setActionDraft] = useState(null) // { turn, fields } om draget visas medan spelaren skriver
  const [tab, setTab] = useState('nu') // fliken på en smal skärm
  const [scenarioOpen, setScenarioOpen] = useState(false)
  const [bigMap, setBigMap] = useState(false)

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

  async function handleSubmit(fields) {
    const saved = await save('action', () =>
      createOwnAction(scenarioId, { actor_id: actorId, ...fields }),
    )
    if (saved) playDrop(QUIET) // spelarvyns enda ljud, resten hörs från projektorn
    return saved
  }

  if (gone) return <MissingRun forPlayer />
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
  const finished = scenario.status === 'finished'
  const ownActions = actionsOf(me)
  const places = scenario.tokens
    .filter((token) => token.actor_id === actorId)
    .map((token) => ({ ...token, zone: zoneAt(scenario.zones, token) }))
  const turnCards = scenario.cards.filter((card) => card.drawn_turn === turn)

  const turnEvents = scenario.events.filter((event) => event.turn === turn)

  const on = (id) => tabClass(tab, id)
  const hasZones = scenario.zones.length > 0
  const tabs = [
    { id: 'nu', label: 'Nu', content: `${turn} ${revealed} ${turnEvents.length} ${finished}` },
    {
      id: 'laget',
      label: 'Läget',
      content: JSON.stringify([
        turnCards.map((card) => card.id),
        scenario.facts.map((fact) => [fact.id, fact.revoked_turn]),
        scenario.indicators.map((indicator) => indicator.value),
      ]),
    },
    { id: 'mitt', label: readOnly ? 'Laget' : 'Mitt' },
    (scenario.has_map || hasZones) && {
      id: 'karta',
      label: 'Karta',
      content: JSON.stringify(scenario.tokens.map(({ id, x, y }) => [id, x, y])),
    },
  ].filter(Boolean)

  const errorAt = (place) =>
    saveError?.place === place && (
      <p role="alert" className="mt-3 text-red-400">
        {saveError.text}
      </p>
    )

  const task = playerTask(scenario, me, { readOnly })
  const hasScenarioIntro = Boolean(scenario.question || scenario.time_scale || scenario.background)

  return (
    <ModeContext value={scenario.mode}>
      <main className="flex flex-col gap-5 max-lg:pb-24" style={{ '--actor': me.color }}>
        {/* 1. Sidhuvud alltid allra överst: vem du spelar, vilket drag, timer och ljud. */}
        <header className="actor-surface flex flex-wrap items-center justify-between gap-x-8 gap-y-2 px-6 py-4 max-lg:px-4 max-lg:py-3">
          <div className="min-w-0">
            <p className="font-mono text-xs tracking-widest text-accent uppercase">
              {readOnly ? (
                <span>Lagmedlem (läsvy) · </span>
              ) : (
                <span className="max-lg:hidden">Du spelar · </span>
              )}
              {scenario.title}
            </p>
            <h1 className="font-mono text-3xl font-bold wrap-anywhere max-lg:text-xl">{me.name}</h1>
            {me.goal && <p className="text-muted max-lg:hidden">{me.goal}</p>}
            {readOnly && (
              <p className="mt-1 text-sm text-muted">
                Bara läsning. Prata ihop er i laget – er skrivare lämnar in handlingen.
              </p>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="text-right">
              <p className="font-mono text-3xl font-bold text-accent max-lg:text-xl">DRAG {turn}</p>
              {scenario.turn_labels?.[String(turn)] && (
                <p className="font-mono text-sm font-bold text-ink">
                  {scenario.turn_labels[String(turn)]}
                </p>
              )}
            </div>
            {!finished && <DecisionTimer scenario={scenario} />}
            <SoundToggle />
          </div>
          <p className="basis-full lg:hidden" aria-live="polite">
            <strong className="font-mono text-accent">Nu:</strong> {task}
          </p>
          {error && (
            <p className="basis-full text-sm text-muted">
              Ingen kontakt med servern. Visar det senaste läget.
            </p>
          )}
        </header>

        {/* 2. Kompakt, ihopfälld referensrad: bakgrund/analysfråga och spelregler ett klick bort
            utan att knuffa ned skrivboxarna under skärmkanten. */}
        <div
          className={`flex flex-col gap-3 ${
            hasScenarioIntro ? 'lg:grid lg:grid-cols-2 lg:items-start lg:gap-4' : ''
          } ${on('laget')}`}
        >
          {hasScenarioIntro && (
            <details
              open={scenarioOpen}
              onToggle={(event) => setScenarioOpen(event.currentTarget.open)}
              className="panel px-4 py-2.5"
            >
              <summary className="flex cursor-pointer items-center justify-between gap-2 font-mono text-sm font-bold tracking-wider text-accent uppercase">
                <span>Analysfrågan &amp; bakgrund</span>
                <span className="text-xs font-normal text-muted" aria-hidden="true">
                  {scenarioOpen ? 'Dölj ▴' : 'Visa ▾'}
                </span>
              </summary>
              <div className="mt-3 space-y-3 border-t border-line pt-3">
                {scenario.question && (
                  <p className="text-lg leading-snug wrap-anywhere text-ink">{scenario.question}</p>
                )}
                {scenario.time_scale && (
                  <p className="font-mono text-sm text-muted">
                    <strong className="text-ink">Tidsram:</strong> {scenario.time_scale}
                  </p>
                )}
                {scenario.background && <Background text={scenario.background} startOpen />}
              </div>
            </details>
          )}
          <HowToPlay forPlayer startOpen={false} mode={scenario.mode} />
        </div>

        {/* 3. Kompakt stegrad på bred skärm (på mobilen står uppgiften i sidhuvudet). */}
        {!finished && (
          <div className="contents max-lg:hidden">
            <TurnStepper phase={phaseOf(scenario)} instruction={task} />
          </div>
        )}

        {finished && (
          <Feature name="reflections">
            <section className={on('nu')}>
              <SectionTitle>Efter spelet</SectionTitle>
              <div className="panel p-4">
                {readOnly ? (
                  <p className="text-muted">
                    {scenario.goals_revealed
                      ? 'Omgången är avslutad och de dolda målen är avslöjade.'
                      : 'Omgången är avslutad. Prata ihop er i laget – er skrivare lämnar lagets gemensamma svar.'}
                  </p>
                ) : (
                  <ReflectionForm scenario={scenario} me={me} others={others} />
                )}
              </div>
            </section>
          </Feature>
        )}

        {/* 4. Tvåkolumns-arbetsyta: vänster = det jag agerar på nu, höger = beslutsstöd. */}
        <div className="flex flex-col gap-6 lg:grid lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start">
          <div className={COLUMN}>
            {turnEvents.length > 0 && (
              <section className={`order-1 ${on('nu')}`}>
                <SectionTitle>Nytt i draget</SectionTitle>
                <GmEvents events={turnEvents} />
              </section>
            )}

            {turnCards.length > 0 && (
              <section className={`order-1 space-y-4 ${on('laget')}`}>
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

            <section className={`${revealed ? 'order-3' : 'order-2'} ${on('nu')}`}>
              <SectionTitle>{readOnly ? 'Lagets drag' : 'Mitt drag'}</SectionTitle>
              <div className="panel space-y-6 p-4">
                {ownActions.map((action) => (
                  <OwnAction
                    key={action.id}
                    action={action}
                    actors={scenario.actors}
                    turnActions={turnActions}
                    revealed={revealed}
                    animate={news.includes(`action-${action.id}`)}
                    places={places}
                    facts={scenario.facts}
                    cards={me.capabilities}
                    onSave={
                      readOnly
                        ? undefined
                        : (id, fields) => save('action', () => updateOwnAction(id, fields))
                    }
                  />
                ))}
                {ownActions.length === 0 && revealed && (
                  <p>
                    {readOnly
                      ? 'Spelledaren har visat handlingarna utan lagets.'
                      : 'Spelledaren har visat handlingarna utan din. Be spelledaren om du vill lägga till en.'}
                  </p>
                )}
                {ownActions.length === 0 && !revealed && finished && <p>Omgången är avslutad.</p>}
                {!readOnly &&
                  ownActions.length === 0 &&
                  (revealed || finished) &&
                  actionDraft?.turn === turn && (
                    <UnsavedDraft
                      reason="Handlingarna visades innan du hann skicka in. Kopiera texten eller läs upp den för spelledaren."
                      text={formatActionDraft(actionDraft.fields)}
                      onDismiss={() => setActionDraft(null)}
                    />
                  )}
                {ownActions.length === 0 &&
                  !revealed &&
                  !finished &&
                  (readOnly ? (
                    <p className="text-muted">
                      Väntar på att lagets skrivare lämnar in er handling.
                    </p>
                  ) : (
                    <ActionForm
                      key={turn} // nytt drag ger ett tomt formulär
                      places={places}
                      facts={scenario.facts.filter((fact) => fact.revoked_turn === null)}
                      hand={me.capabilities.filter((card) => card.in_hand && card.uses_left !== 0)}
                      otherActors={others}
                      submitLabel="Lämna in handlingen"
                      onDraftChange={(fields) =>
                        setActionDraft(fields ? { turn, fields } : null)
                      }
                      onSave={handleSubmit}
                    />
                  ))}
                {!readOnly && errorAt('action')}
              </div>
            </section>

            {/* När handlingarna avslöjas lyfts de andras handlingar upp överst så att spelaren
                direkt kan läsa dem och skriva motargument. */}
            <section
              className={`${revealed ? `order-2 ${on('nu')}` : 'order-4 max-lg:hidden'}`}
            >
              <SectionTitle>De andras handlingar</SectionTitle>
              {!revealed && (
                <p className="mb-3 text-muted">Visas när spelledaren visar alla samtidigt.</p>
              )}
              {!readOnly && errorAt('counter')}
              <div className="space-y-4">
                {others.map((actor) => (
                  <OtherActor
                    key={actor.id}
                    actor={actor}
                    actors={scenario.actors}
                    actions={actionsOf(actor)}
                    turnActions={turnActions}
                    facts={scenario.facts}
                    revealed={revealed}
                    news={news}
                    ownActorId={actorId}
                    onAddCounter={
                      readOnly
                        ? undefined
                        : (id, text) => save('counter', () => createCounter(id, text))
                    }
                    onDeleteCounter={
                      readOnly ? undefined : (id) => save('counter', () => deleteOwnCounter(id))
                    }
                  />
                ))}
              </div>
            </section>
          </div>

          <div className={COLUMN}>
            <section className={on('mitt')}>
              {me.goal && <p className="mb-6 lg:hidden">{me.goal}</p>}
              <SectionTitle>{readOnly ? 'Lagets dolda mål' : 'Mitt dolda mål'}</SectionTitle>
              {!me.secret_goal && (
                <p className="text-muted">
                  {readOnly ? 'Laget har inget dolt mål.' : 'Du har inget dolt mål.'}
                </p>
              )}
              {me.secret_goal && !scenario.goals_revealed && <SecretGoal goal={me.secret_goal} />}
              {me.secret_goal && scenario.goals_revealed && <GoalResult actor={me} />}
            </section>

            {me.capabilities.length > 0 && (
              <section className={on('mitt')}>
                <SectionTitle>{readOnly ? 'Lagets förmågekort' : 'Mina förmågekort'}</SectionTitle>
                <CapabilityHand cards={me.capabilities} showUses />
              </section>
            )}

            {!scenario.has_map && hasZones && (
              <div className={on('karta')}>
                <OwnMap zones={scenario.zones} />
              </div>
            )}

            {scenario.has_map && (
              <section className={on('karta')}>
                <div className="mb-4 flex items-center justify-between gap-3">
                  <h2 className="flex flex-1 items-center gap-3 font-mono text-xl font-bold tracking-widest uppercase">
                    <span className="h-5 w-1.5 bg-accent" />
                    Karta
                    <span className="h-px flex-1 bg-line" />
                  </h2>
                  <Button secondary type="button" onClick={() => setBigMap(true)}>
                    Förstora
                  </Button>
                </div>
                <Map
                  tokens={scenario.tokens}
                  annotations={scenario.annotations}
                  actors={scenario.actors}
                  zones={scenario.zones}
                  mapTemplate={scenario.map_template}
                  mapImageId={scenario.map_image_id}
                  mapOverlay={scenario.map_overlay}
                  zoneHelp
                  ownActorId={actorId}
                />
                {places.length > 0 && (
                  <p className="mt-2 text-sm text-muted">
                    {readOnly ? 'Lagets markörer har vit ram.' : 'Dina markörer har vit ram.'}
                    {places.some((place) => !place.confirmed) &&
                      ' Är ramen streckad är markören dold för de andra.'}
                  </p>
                )}
                <MapModal open={bigMap} title="Karta" onClose={() => setBigMap(false)}>
                  <Map
                    tokens={scenario.tokens}
                    annotations={scenario.annotations}
                    actors={scenario.actors}
                    zones={scenario.zones}
                    mapTemplate={scenario.map_template}
                    mapImageId={scenario.map_image_id}
                    mapOverlay={scenario.map_overlay}
                    zoneHelp
                    ownActorId={actorId}
                  />
                  {places.length > 0 && (
                    <p className="text-sm text-muted">
                      {readOnly ? 'Lagets markörer har vit ram.' : 'Dina markörer har vit ram.'}
                      {places.some((place) => !place.confirmed) &&
                        ' Är ramen streckad är markören dold för de andra.'}
                    </p>
                  )}
                </MapModal>
              </section>
            )}

            <Feature name="facts">
              <section className={`max-lg:order-2 ${on('laget')}`}>
                <SectionTitle>Läget</SectionTitle>
                <div className="panel p-5">
                  <FactList facts={scenario.facts} turn={turn} />
                </div>
              </section>
            </Feature>

            {scenario.indicators.length > 0 && (
              <div className={`max-lg:order-3 ${on('laget')}`}>
                <IndicatorMeters indicators={scenario.indicators} turn={turn} />
              </div>
            )}
          </div>
        </div>

        <Feature name="public_timeline">
          <div className={on('laget')}>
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
          </div>
        </Feature>

        <TabBar tabs={tabs} active={tab} onChange={setTab} />
      </main>
    </ModeContext>
  )
}

export default PlayerGame
