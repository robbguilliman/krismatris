import { useContext, useState } from 'react'
import ActionForm from './ActionForm.jsx'
import ActionOutcome from './ActionOutcome.jsx'
import AdjudicateForm from './AdjudicateForm.jsx'
import Button from './Button.jsx'
import CoordinationBadge from './CoordinationBadge.jsx'
import CounterArguments from './CounterArguments.jsx'
import Feature from './Feature.jsx'
import InsightButton from './InsightButton.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import SupportingFacts from './SupportingFacts.jsx'
import { coordinationInfo } from './coordination.js'
import { MainSlot } from './mainSlot.js'

const NO_TOOLS = {}
const HALF = 'min-w-0 flex-1 basis-72 space-y-3 empty:hidden'

// canAdjudicate är true när dragets handlingar är avslöjade. Innan dess kan spelledaren avgöra
// ändå, med en motivering.
// capabilities är aktörens förmågekort, både använda och oanvända.
// cardEffect är händelsekortens sammanlagda effekt för aktören i draget.
// moves är förflyttningarna som följde av handlingen.
// moving finns bara i det aktuella draget: markörerna som kan flyttas, se MoveToken.
// facts är alla fakta och indicators alla indikatorer i scenariot.
// hideDecision döljer bedömningen medan gruppen går igenom motargumenten. Det ifyllda finns kvar.
// tools är det som går att göra med kortet. Det som saknas visas inte:
//   onUpdate, onAddInsight     i alla drag. Utan dem går kortet bara att läsa, som i rapporten
//   onAdjudicate, onReopen     bara i det aktuella draget, liksom resten
//   onLock, onUnlock           visar siffran före slaget, eller gör bedömningen ändringsbar igen
//   onAddFact, onRevokeFact, onChangeIndicator, onDeleteIndicatorChange, onDeleteCounter
//   suggestionsFor(actionId)   förslag på fakta när en indikator bytte nivå
function ActionCard({
  action,
  actors = [],
  turnActions = [],
  canAdjudicate = false,
  capabilities,
  cardEffect = 0,
  moves = [],
  moving,
  places,
  facts,
  indicators,
  hideDecision = false,
  tools = NO_TOOLS,
}) {
  const { onUpdate, onAdjudicate, onReopen, onAddInsight, onDeleteCounter } = tools
  const [editing, setEditing] = useState(false)
  const [early, setEarly] = useState(false) // avgör innan handlingarna är avslöjade
  const adjudicated = action.success !== null
  const canEdit = Boolean(onUpdate) && !action.lapsed
  const [wasAdjudicated, setWasAdjudicated] = useState(adjudicated) // läget när kortet först visades

  async function handleSave(fields) {
    const saved = await onUpdate(action.id, fields)
    if (saved) setEditing(false)
    return saved
  }

  async function handleReopen(reason) {
    const reopened = await onReopen(action.id, reason)
    if (reopened) setWasAdjudicated(false) // nästa slag ska rulla igen
    return reopened
  }

  const otherActors = actors.filter((item) => item.id !== action.actor_id)
  const coord = coordinationInfo(action, turnActions, actors, canAdjudicate || adjudicated)
  const mainSlot = useContext(MainSlot)

  const details = [
    ['Önskat resultat', action.desired_result],
    ['Argument för', action.pro_arguments],
  ]

  // Håll CounterArguments och AdjudicateForm monterade även under Redigera så påbörjad
  // bedömning och redan hämtat AI-råd inte går förlorade.
  return (
    <article className="space-y-3 border border-line bg-night/80 p-3">
      {editing && (
        <ActionForm
          action={action}
          places={places}
          facts={facts.filter((fact) => fact.revoked_turn === null)}
          otherActors={otherActors}
          onSave={handleSave}
          onCancel={() => setEditing(false)}
        />
      )}
      <div hidden={editing} className="space-y-3">
      <p className="text-lg leading-snug whitespace-pre-line">{action.description}</p>
      <CoordinationBadge
        action={action}
        turnActions={turnActions}
        actors={actors}
        revealed={canAdjudicate || adjudicated}
      />
      {/* Argumenten bredvid varandra när de får plats, annars under varandra. */}
      <div className="flex flex-wrap items-start gap-x-6 gap-y-3">
        <div className={HALF}>
          {details.map(
            ([label, text]) =>
              text && (
                <div key={label}>
                  <h4 className="font-mono text-sm text-accent">{label}</h4>
                  <p className="whitespace-pre-line">{text}</p>
                </div>
              ),
          )}
          <SupportingFacts
            facts={facts.filter((fact) => action.supporting_fact_ids.includes(fact.id))}
            showHint={!adjudicated && canEdit}
          />
        </div>
        <div className={HALF}>
          <CounterArguments
            text={action.counter_arguments}
            onSave={
              canEdit && canAdjudicate && !adjudicated
                ? (text) => onUpdate(action.id, { counter_arguments: text })
                : undefined
            }
          />
          <PlayerCounters
            counters={action.player_counters}
            onDelete={adjudicated ? undefined : onDeleteCounter}
          />
        </div>
      </div>
      {action.lapsed && (
        <p>
          <span className="inline-block border-4 border-muted px-3 py-1 font-mono text-xl font-bold tracking-wider text-muted">
            UTGICK
          </span>
          <span className="mt-1 block text-sm text-muted">
            Draget avslutades innan handlingen avgjordes.
          </span>
        </p>
      )}
      {!adjudicated && !action.lapsed && !onUpdate && (
        <p className="text-sm text-muted">Inte avgjord än.</p>
      )}
      {!adjudicated && canEdit && (
        <div className="flex flex-wrap gap-3">
          <Button secondary onClick={() => setEditing(true)}>
            Redigera
          </Button>
          {onAdjudicate && !canAdjudicate && !early && !action.announced && (
            <Button secondary type="button" onClick={() => setEarly(true)}>
              Avgör ändå
            </Button>
          )}
        </div>
      )}
      {!adjudicated && onAdjudicate && (canAdjudicate || early || action.announced) && (
        <MainSlot value={editing ? null : mainSlot}>
          <div hidden={hideDecision}>
            <AdjudicateForm
              action={action}
              hand={capabilities.filter((card) => card.in_hand)}
              wishedIds={action.chosen_capability_ids}
              cardEffect={cardEffect}
              mutualPartner={coord?.mutual ? coord.target : null}
              mutualPartnerAction={
                coord?.mutual
                  ? (turnActions.find((item) => item.actor_id === coord.target.id) ?? null)
                  : null
              }
              onAdjudicate={(strong) => onAdjudicate(action.id, strong)}
              onLock={(strong) => tools.onLock(action.id, strong)}
              onUnlock={() => tools.onUnlock(action.id)}
            />
          </div>
        </MainSlot>
      )}
      {adjudicated && (
        <ActionOutcome
          action={action}
          animate={!wasAdjudicated}
          capabilities={capabilities}
          moves={moves}
          moving={moving}
          facts={facts}
          indicators={indicators}
          tools={tools}
          onReopen={onReopen && handleReopen}
        />
      )}
      {onAddInsight && (
        <Feature name="insights">
          <div className="relative">
            <InsightButton actionId={action.id} onAdd={onAddInsight} />
          </div>
        </Feature>
      )}
      </div>
    </article>
  )
}

export default ActionCard
