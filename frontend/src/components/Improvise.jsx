import { useState } from 'react'
import { createActor, createCard, createEvent, createToken } from '../api.js'
import Button from './Button.jsx'
import ImproviseActor from './ImproviseActor.jsx'
import ImproviseCard from './ImproviseCard.jsx'
import ImproviseEvent from './ImproviseEvent.jsx'
import ImproviseToken from './ImproviseToken.jsx'
import ReasonField from './ReasonField.jsx'
import { useFeature } from '../features.js'
import { ACTOR_COLORS } from './setupDraft.js'
import { isRevealed } from './turnPhase.js'

// Lila, orange och turkos när startfärgerna är upptagna.
const COLORS = [...ACTOR_COLORS, '#a855f7', '#f97316', '#14b8a6']

const EMPTY = {
  card: { title: '', text: '', modifier: 0, actorId: '' },
  token: { label: '', actorId: '', confirmed: true, x: null, y: null },
  actor: { name: '', goal: '', color: null }, // null = den första lediga färgen
  event: { text: '', fact: '', indicatorId: '', delta: null },
}

const toId = (value) => (value === '' ? null : Number(value))

// Panelen där spelledaren improviserar mitt i spelet. Allt hör till omgången, inte till mallen.
// onSave(ändring) gör anropet, hämtar scenariot på nytt och returnerar true om det gick bra.
function Improvise({ scenario, turnOpen, onSave }) {
  const [choice, setChoice] = useState(null)
  const [drafts, setDrafts] = useState(EMPTY)
  const [reason, setReason] = useState('')
  const [saving, setSaving] = useState(false)
  const [failed, setFailed] = useState(false)
  const [saved, setSaved] = useState(null) // vad som sparades senast

  const hasDeck = useFeature('event_deck')

  const usedColors = scenario.actors.map((actor) => actor.color)
  const freeColor = COLORS.find((color) => !usedColors.includes(color)) ?? COLORS.at(-1)
  const actorDraft = { ...drafts.actor, color: drafts.actor.color ?? freeColor }
  const { card, token, event } = drafts
  const setDraft = (name) => (fields) => setDrafts({ ...drafts, [name]: fields })

  const choices = [
    hasDeck && {
      key: 'card',
      name: 'Ny händelse',
      form: (
        <ImproviseCard
          fields={card}
          actors={scenario.actors}
          turnOpen={turnOpen}
          onChange={setDraft('card')}
        />
      ),
      save: () =>
        createCard(scenario.id, {
          title: card.title,
          text: card.text,
          modifier: card.modifier,
          actor_id: toId(card.actorId),
          draw: true,
          force: true, // motiveringen finns redan, så draget får ha börjat avgöras
          reason,
        }),
    },
    // Utan karta i appen finns det ingenstans att ställa en markör.
    scenario.has_map && {
      key: 'token',
      name: 'Ny markör',
      ready: token.x !== null,
      form: <ImproviseToken fields={token} scenario={scenario} onChange={setDraft('token')} />,
      save: () =>
        createToken(scenario.id, {
          label: token.label,
          actor_id: toId(token.actorId),
          confirmed: token.confirmed,
          x: token.x,
          y: token.y,
          reason,
        }),
    },
    {
      key: 'actor',
      name: 'Ny aktör',
      form: (
        <ImproviseActor
          fields={actorDraft}
          revealed={isRevealed(scenario) || !turnOpen}
          onChange={setDraft('actor')}
        />
      ),
      save: () => createActor(scenario.id, { ...actorDraft, force: true, reason }),
    },
    {
      key: 'event',
      name: hasDeck ? 'Spelledarhändelse' : 'Ny händelse',
      form: (
        <ImproviseEvent
          fields={event}
          indicators={scenario.indicators}
          onChange={setDraft('event')}
        />
      ),
      save: () =>
        createEvent(scenario.id, {
          text: event.text,
          fact: event.fact.trim() || null,
          indicator_id: toId(event.indicatorId),
          delta: event.delta,
          reason,
        }),
    },
  ].filter(Boolean)
  const chosen = choices.find(({ key }) => key === choice)

  function choose(key) {
    setChoice(key === choice ? null : key)
    setSaved(null)
    setFailed(false)
  }

  async function handleSubmit(submit) {
    submit.preventDefault()
    if (saving) return
    setSaving(true)
    const done = await onSave(chosen.save)
    setSaving(false)
    setFailed(!done)
    if (!done) return
    setDrafts({ ...drafts, [choice]: EMPTY[choice] })
    setReason('')
    setChoice(null)
    setSaved(chosen.name)
  }

  return (
    <details className="panel px-6 py-4">
      <summary className="cursor-pointer font-mono text-lg font-bold text-accent">Ingrip</summary>
      <div className="mt-4 max-w-3xl space-y-4">
        <p className="text-sm text-muted">
          Lägg till något mitt i spelet. Det hör bara till den här omgången och försvinner vid en
          nollställning. Mallen ändras inte.
        </p>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Vad vill du lägga till?">
          {choices.map(({ key, name }) => (
            <Button
              key={key}
              secondary
              type="button"
              aria-expanded={key === choice}
              onClick={() => choose(key)}
            >
              {name} {key === choice ? '▴' : '▾'}
            </Button>
          ))}
        </div>
        {saved && <p aria-live="polite">{saved} är sparad.</p>}
        {chosen && (
          <form onSubmit={handleSubmit} aria-label={chosen.name} className="space-y-4">
            {chosen.form}
            <ReasonField value={reason} onChange={setReason} />
            {failed && (
              <p role="alert" className="text-red-400">
                Det gick inte att spara. Felet står överst på sidan.
              </p>
            )}
            <Button disabled={saving || chosen.ready === false || !reason.trim()}>
              {chosen.key === 'card' ? 'Dra kortet nu' : 'Lägg till'}
            </Button>
          </form>
        )}
      </div>
    </details>
  )
}

export default Improvise
