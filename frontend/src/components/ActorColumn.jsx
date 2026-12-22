import { useState } from 'react'
import ActionCard from './ActionCard.jsx'
import ActionForm from './ActionForm.jsx'
import Button from './Button.jsx'
import CapabilityHand from './CapabilityHand.jsx'
import SecretGoal from './SecretGoal.jsx'
import UnsavedDraft from './UnsavedDraft.jsx'
import { formatActionDraft } from './draftText.js'
import { cardEffectFor, formatModifier } from './cardEffect.js'
import { isDecided } from './turnPhase.js'
import { MainSlot } from './mainSlot.js'
import { describeZone, zoneAt } from './zoneAt.js'

// actions är aktörens handlingar i det aktuella draget.
// Har draget börjat avgöras säger en regel nej till en extra handling, se OverrideDialog.
// cards är händelsekorten som har dragits i draget.
// tokens är alla markörer på kartan. moves är dragets förflyttningar.
// facts är alla fakta i scenariot, även upphävda.
// selection är den valda markören, { tokenId, actionId }, eller null.
// canAdjudicate är true när dragets handlingar är avslöjade.
// tools är det som går att göra med handlingskorten, se ActionCard.
// countering är true i steget Motargument. Då visas bara handlingen och det som talar emot.
// hideDecision döljer bedömningen, se ActionCard.
// deciding är true i steget Avgör. Då döljs målet och korten, så att bedömningen får plats, och den
// första handlingen som inte är klar får huvudknappen.
// slot är huvudknappens plats, se mainSlot.js, eller null när det är en annan aktör som gäller.
// formStatus och formHint visas bredvid huvudknappen när aktören ska lägga sin handling.
// waitForPlayer är true i flerskärmsläge för aktörer med egen spelarskärm: döljer formuläret bakom
// en reservknapp så att spelledaren/sekreteraren ser ett lugnt vänteläge i stället.
function ActorColumn({
  actor,
  actors = [],
  actions,
  turnActions = [],
  cards,
  tokens,
  zones,
  moves,
  facts,
  selection,
  onSelect,
  canAdjudicate,
  indicators,
  tools,
  countering = false,
  hideDecision = false,
  deciding = false,
  waitForPlayer = false,
  slot = null,
  formStatus,
  formHint,
  onCreateAction,
  onRestoreCapability,
}) {
  const [manualEntry, setManualEntry] = useState(false)
  const [addingExtra, setAddingExtra] = useState(false)
  const [gmDraft, setGmDraft] = useState(null) // osparad text om aktören lämnar in från mobilen samtidigt
  const cardEffect = cardEffectFor(actor.id, cards)
  const showForm = (actions.length === 0 && (!waitForPlayer || manualEntry)) || addingExtra
  const showWaiting = actions.length === 0 && waitForPlayer && !manualEntry && !countering
  const current = deciding
    ? (actions.find((action) => !isDecided(action)) ?? actions.find((action) => !action.narrative))
    : undefined

  const withZone = (token) => ({ ...token, zone: zoneAt(zones, token) })
  const places = tokens.filter((token) => token.actor_id === actor.id).map(withZone)
  const neutral = tokens.filter((token) => token.actor_id === null).map(withZone)
  const moving = {
    options: [...places, ...neutral].map(({ id, label, zone }) => ({
      id,
      label,
      place: zone ? zone.name : 'utanför zonerna',
    })),
    selection,
    onSelect,
  }

  async function handleCreate(fields) {
    const saved = await onCreateAction({ actor_id: actor.id, ...fields })
    if (saved) {
      setManualEntry(false)
      setAddingExtra(false)
      setGmDraft(null)
    }
    return saved
  }

  return (
    <section
      className="actor-surface p-4"
      style={{ '--actor': actor.color }}
    >
      <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
      <div hidden={countering || (deciding && actions.length > 0)}>
        {actor.gm_controlled && <p className="text-sm text-accent">Styrs av spelledaren</p>}
        <p className="mt-1 text-sm text-muted">{actor.goal || 'Inget mål angivet'}</p>
        {actor.secret_goal && <SecretGoal goal={actor.secret_goal} />}
        {actor.capabilities.length > 0 && (
          <CapabilityHand title="Förmågekort" cards={actor.capabilities} onRestore={onRestoreCapability} />
        )}
        {places.length > 0 && (
          <ul className="mt-3 space-y-1 text-sm">
            {places.map(({ id, label, zone, confirmed }) => (
              <li key={id}>
                <span className="font-mono font-bold">{label}:</span>{' '}
                <span className="text-muted">
                  {zone ? describeZone(zone) : 'utanför zonerna'}
                  {!confirmed && ' (dold för de andra)'}
                </span>
              </li>
            ))}
          </ul>
        )}
        {cardEffect !== 0 && (
          <p className="mt-3 inline-block bg-ink px-2 py-1 font-mono text-sm font-bold text-night">
            Händelsekort {formatModifier(cardEffect)} på slaget
          </p>
        )}
      </div>

      <div className="mt-4 space-y-4">
        {actions.map((action) => (
          <MainSlot key={action.id} value={action === current ? slot : null}>
            <ActionCard
              action={action}
              actors={actors}
              turnActions={turnActions}
              canAdjudicate={canAdjudicate}
              capabilities={actor.capabilities}
              cardEffect={cardEffect}
              moves={moves.filter((move) => move.action_id === action.id)}
              moving={moving}
              places={places}
              facts={facts}
              indicators={indicators}
              hideDecision={hideDecision}
              tools={tools}
            />
          </MainSlot>
        ))}
        {countering && actions.length === 0 && (
          <p className="text-muted">Ingen handling i det här draget.</p>
        )}
        {!showForm && gmDraft && (
          <UnsavedDraft
            reason="Aktören lämnade in sin handling från mobilen medan du skrev. Här är texten du påbörjade."
            text={formatActionDraft(gmDraft)}
            onDismiss={() => setGmDraft(null)}
          />
        )}
        {showWaiting && (
          <div className="space-y-3 border-t border-line pt-4">
            <p className="text-muted">
              {deciding
                ? 'Ingen handling inlämnad i det här draget.'
                : 'Väntar på inlämning från aktörens skärm.'}
            </p>
            <Button secondary type="button" onClick={() => setManualEntry(true)}>
              Skriv in handling åt {actor.name}
            </Button>
          </div>
        )}
        {showForm && (
          <div hidden={countering}>
            <MainSlot value={current ? null : slot}>
              <ActionForm
                places={places}
                status={formStatus}
                hint={formHint}
                facts={facts.filter((fact) => fact.revoked_turn === null)}
                otherActors={actors.filter((item) => item.id !== actor.id)}
                onSave={handleCreate}
                onDraftChange={setGmDraft}
                onCancel={
                  addingExtra || manualEntry
                    ? () => {
                        setAddingExtra(false)
                        setManualEntry(false)
                        setGmDraft(null)
                      }
                    : undefined
                }
              />
            </MainSlot>
          </div>
        )}
        {!showForm && !showWaiting && !countering && (
          <Button secondary onClick={() => setAddingExtra(true)}>
            Lägg till en handling till
          </Button>
        )}
      </div>
    </section>
  )
}

export default ActorColumn
