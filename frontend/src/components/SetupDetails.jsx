import { useEffect, useRef } from 'react'
import AiButtons from './AiButtons.jsx'
import { AiNote } from './SetupAi.jsx'
import DetailRows from './DetailRows.jsx'
import EventCardFields from './EventCardFields.jsx'
import SectionTitle from './SectionTitle.jsx'
import SelectField from './SelectField.jsx'
import TextField from './TextField.jsx'
import {
  MAX_CARDS,
  MAX_FACTS,
  MAX_INDICATORS,
  MAX_OWN_TOKENS,
  actorsWithoutToken,
  chosenActors,
  newCard,
  newIndicator,
  newToken,
  startZone,
  tokenSlot,
  usedZones,
} from './setupDraft.js'
import { blankParts, filledParts } from './setupSuggestions.js'

// En del av steg 4, med sina egna AI-knappar. problem är { part, text }, det som stoppade Nästa.
function Part({ id, title, text, what, draft, notes, problem, onAsk, ai, children }) {
  const ref = useRef(null)
  const error = problem?.part === id ? problem.text : null

  useEffect(() => {
    if (error) ref.current.scrollIntoView({ block: 'center' })
  }, [error, problem])

  return (
    <section ref={ref} className="space-y-3">
      <SectionTitle as="h3">{title}</SectionTitle>
      <p className="max-w-3xl text-sm text-muted">{text}</p>
      {children}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
      <AiNote text={notes[id]} />
      <AiButtons
        {...ai}
        pickModel
        what={what}
        kind="part"
        wait="Det tar 10 till 20 sekunder."
        canSuggest={blankParts(draft).includes(id)}
        replaces={filledParts(draft).includes(id) ? title : null}
        onAsk={(redo) => onAsk(id, [id], redo)}
      />
    </section>
  )
}

// Steg 4: allt som är valfritt. Varje del går att skriva för hand eller fylla i med AI.
// onAsk(nyckel, delar, redo) frågar AI:n, och notes[nyckel] är vad den gjorde senast.
function SetupDetails({ draft, onChange, notes, problem, onAsk, ai }) {
  const actors = chosenActors(draft).map((actor, index) => [index, actor.name.trim()])
  const toIndex = (value) => (value === '' ? null : Number(value))
  const zones = usedZones(draft)
  const part = { draft, notes, problem, onAsk, ai }
  const automatic = actorsWithoutToken(draft).map((actor) => {
    const zone = startZone(actor, draft.actors.indexOf(actor), zones)
    return zone && `${actor.name.trim()} (${zone.name})`
  })

  return (
    <div className="space-y-8">
      <Part
        {...part}
        id="event_cards"
        title="Händelsekort"
        what="händelsekort"
        text="Spelledaren drar ett kort när det passar. Plus eller minus gäller slagen i det draget."
      >
        <DetailRows
          name="Händelsekort"
          addLabel="Nytt händelsekort"
          items={draft.cards}
          max={MAX_CARDS}
          newItem={newCard}
          onChange={(cards) => onChange({ cards })}
        >
          {(card, setCard) => (
            <EventCardFields
              card={card}
              actorField="actor"
              actors={actors}
              onChange={(changed) =>
                setCard({
                  ...changed,
                  actor: changed.actor === null ? null : toIndex(changed.actor),
                })
              }
            />
          )}
        </DetailRows>
      </Part>

      <Part
        {...part}
        id="indicators"
        title="Indikatorer"
        what="indikatorer"
        text="Mätare från 0 till 10 som spelledaren ändrar under spelet, till exempel förtroende."
      >
        <DetailRows
          name="Indikator"
          addLabel="Ny indikator"
          items={draft.indicators}
          max={MAX_INDICATORS}
          newItem={newIndicator}
          onChange={(indicators) => onChange({ indicators })}
        >
          {(item, setItem) => (
            <div className="grid gap-3 sm:grid-cols-2">
              <TextField
                label="Vad mäts?"
                value={item.name}
                onChange={(name) => setItem({ ...item, name })}
                maxLength={30}
                required
              />
              <TextField
                label="Beskrivning (valfritt)"
                value={item.description}
                onChange={(description) => setItem({ ...item, description })}
                maxLength={200}
              />
              <SelectField
                label="Startvärde"
                value={item.start_value}
                options={Array.from({ length: 11 }, (_, value) => [value, value])}
                onChange={(value) => setItem({ ...item, start_value: Number(value) })}
              />
              <SelectField
                label="Ett högt värde är"
                value={item.higher_is_better ? 'bra' : 'dåligt'}
                options={[
                  ['bra', 'bra'],
                  ['dåligt', 'dåligt'],
                ]}
                onChange={(value) => setItem({ ...item, higher_is_better: value === 'bra' })}
              />
            </div>
          )}
        </DetailRows>
      </Part>

      <Part
        {...part}
        id="start_facts"
        title="Startfakta"
        what="startfakta"
        text="Det som är sant och känt av alla när spelet börjar."
      >
        <DetailRows
          name="Startfaktum"
          addLabel="Nytt startfaktum"
          items={draft.facts}
          max={MAX_FACTS}
          newItem={() => ''}
          onChange={(facts) => onChange({ facts })}
        >
          {(fact, setFact) => (
            <TextField label="Faktum" value={fact} onChange={setFact} maxLength={120} required />
          )}
        </DetailRows>
      </Part>

      {draft.map ? (
        <Part
          {...part}
          id="tokens"
          title="Markörer på kartan"
          what="markörer"
          text="Det som går att flytta under spelet, till exempel personal eller fordon. En dold markör ser bara aktören själv och spelledaren."
        >
          <DetailRows
            name="Markör"
            addLabel="Ny markör"
            items={draft.tokens}
            max={MAX_OWN_TOKENS}
            newItem={newToken}
            onChange={(tokens) => onChange({ tokens })}
          >
            {(token, setToken) => (
              <div className="grid gap-3 sm:grid-cols-2">
                <TextField
                  label="Markörens namn"
                  value={token.label}
                  onChange={(label) => setToken({ ...token, label })}
                  maxLength={40}
                  required
                />
                <SelectField
                  label="Hör till"
                  value={token.actor ?? ''}
                  options={[['', 'Neutral'], ...actors]}
                  onChange={(value) =>
                    setToken({
                      ...token,
                      actor: toIndex(value),
                      confirmed: value === '' || token.confirmed, // en neutral är aldrig dold
                    })
                  }
                />
                <SelectField
                  label="Står i"
                  value={(token.actor ?? 0) < actors.length ? (tokenSlot(token, draft) ?? '') : ''}
                  options={[['', 'Utanför zonerna'], ...zones.map(({ slot, name }) => [slot, name])]}
                  onChange={(slot) => setToken({ ...token, slot: slot || null })}
                />
                {token.actor !== null && (
                  <SelectField
                    label="Syns för"
                    value={token.confirmed ? 'alla' : 'ägaren'}
                    options={[
                      ['alla', 'Alla'],
                      ['ägaren', 'Bara aktören och spelledaren'],
                    ]}
                    onChange={(value) => setToken({ ...token, confirmed: value === 'alla' })}
                  />
                )}
              </div>
            )}
          </DetailRows>
          {automatic.length > 0 && (
            <p className="text-sm">
              Får en markör med sitt eget namn, eftersom de inte har någon här: {automatic.join(', ')}.
            </p>
          )}
        </Part>
      ) : (
        <section className="space-y-3">
          <SectionTitle as="h3">Markörer på kartan</SectionTitle>
          <p className="text-sm text-muted">Ni har ingen karta i appen, så det finns inga markörer.</p>
        </section>
      )}

      <Part
        {...part}
        id="ai_material"
        title="Underlag och kriterier till AI-rådgivaren"
        what="underlag och kriterier"
        text="AI-rådgivaren läser det här när den föreslår hur starka argumenten är under spelet. Bara spelledaren ser det."
      >
        <TextField
          label="Underlag (avstånd, tider, resurser, ansvar)"
          value={draft.aiBackground}
          onChange={(aiBackground) => onChange({ aiBackground })}
          maxLength={20000}
          multiline
          rows={6}
        />
        <TextField
          label="Kriterier (vad gör ett argument starkt eller svagt?)"
          value={draft.aiCriteria}
          onChange={(aiCriteria) => onChange({ aiCriteria })}
          maxLength={2000}
          multiline
          rows={4}
        />
      </Part>
    </div>
  )
}

export default SetupDetails
