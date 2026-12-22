import { useId, useState } from 'react'
import Button from './Button.jsx'
import Feature from './Feature.jsx'
import FactPicker from './FactPicker.jsx'
import MainAction from './MainAction.jsx'
import TextField from './TextField.jsx'
import WishPicker from './WishPicker.jsx'
import { useFeature } from '../features.js'
import { describeZone } from './zoneAt.js'

const EMPTY_ACTION = {
  description: '',
  desired_result: '',
  pro_arguments: '',
  supporting_fact_ids: [],
  chosen_capability_ids: [],
  coordinated_with_actor_id: null,
}

// Används både för en ny handling och för att redigera en befintlig (skicka in action).
// Motargumenten skrivs senare, i CounterArguments, när handlingarna är avslöjade.
// onSave sparar och ger tillbaka true om det gick bra. onCancel är valfri.
// places är aktörens markörer med zon. De kan läggas in som argument med ett klick.
// facts är de fakta som gäller och som argumenten kan bygga på.
// status och hint visas bredvid knappen i spelledarvyn, se MainAction.
// hand finns bara i spelarvyn: förmågekorten som spelaren kan önska använda.
function ActionForm({
  action = EMPTY_ACTION,
  places = [],
  facts,
  hand,
  otherActors = [],
  submitLabel = 'Spara handling',
  status,
  hint,
  onSave,
  onCancel,
  onDraftChange,
}) {
  const [fields, setFields] = useState({
    description: action.description,
    desired_result: action.desired_result,
    pro_arguments: action.pro_arguments,
  })
  const [factIds, setFactIds] = useState(action.supporting_fact_ids)
  // Ett valt faktum kan ha upphävts medan formuläret var öppet.
  const validIds = factIds.filter((id) => facts.some((fact) => fact.id === id))
  const [wishedIds, setWishedIds] = useState(action.chosen_capability_ids)
  const [partnerId, setPartnerId] = useState(
    action.coordinated_with_actor_id ? String(action.coordinated_with_actor_id) : '',
  )
  const [saving, setSaving] = useState(false)
  const formId = useId()
  const asksResult = useFeature('desired_result')
  const canCoordinate = useFeature('coordination')

  const setField = (name) => (value) => {
    const next = { ...fields, [name]: value }
    setFields(next)
    onDraftChange?.(next)
  }

  function addPlace({ label, zone }) {
    const text = `${label} är på plats: ${zone.name}.`
    setField('pro_arguments')([fields.pro_arguments, text].filter(Boolean).join('\n'))
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    const saved = await onSave({
      ...fields,
      supporting_fact_ids: validIds,
      ...(canCoordinate && {
        coordinated_with_actor_id: partnerId ? Number(partnerId) : null,
      }),
      // Ett kort kan ha förbrukats medan formuläret var öppet.
      ...(hand && {
        chosen_capability_ids: wishedIds.filter((id) => hand.some((card) => card.id === id)),
      }),
    })
    if (saved) onDraftChange?.(null)
    setSaving(false)
  }

  return (
    <form id={formId} onSubmit={handleSubmit} className="space-y-3">
      <p className="text-sm text-muted">
        Vad gör ni? {asksResult && 'Vad vill ni uppnå? '}Varför borde det lyckas?
      </p>
      <TextField
        label="Handling"
        value={fields.description}
        onChange={setField('description')}
        placeholder="1–2 meningar"
        multiline
        required
      />
      <Feature name="desired_result">
        <TextField
          label="Önskat resultat"
          value={fields.desired_result}
          onChange={setField('desired_result')}
          placeholder="1 mening"
          multiline
        />
      </Feature>
      <TextField
        label="Argument för"
        value={fields.pro_arguments}
        onChange={setField('pro_arguments')}
        placeholder="2–3 korta skäl"
        multiline
      />
      {places.some((place) => place.zone) && (
        <div className="space-y-2 text-sm text-muted">
          <p>Använd kartan. Vem är nära, och varför spelar det roll?</p>
          {places
            .filter((place) => place.zone)
            .map((place) => (
              <Button
                key={place.id}
                secondary
                type="button"
                title={describeZone(place.zone)}
                onClick={() => addPlace(place)}
              >
                + {place.label}, {place.zone.name}
              </Button>
            ))}
        </div>
      )}
      {facts.length > 0 && (
        <FactPicker facts={facts} chosenIds={validIds} onChange={setFactIds} />
      )}
      {hand?.length > 0 && (
        <WishPicker cards={hand} chosenIds={wishedIds} onChange={setWishedIds} />
      )}
      {canCoordinate && otherActors.length > 0 && (
        <div className="space-y-2 border border-line bg-night/60 p-3 text-sm">
          <label className="block space-y-1.5">
            <span className="block font-mono text-accent">
              Samordning med en annan aktör (valfritt)
            </span>
            <span className="block text-xs text-muted">
              Prata först kort ihop er i rummet om ni vill samordna era handlingar i det här
              draget. Välj sedan varandra här innan ni lämnar in (appen skickar ingen avisering
              till den andra spelaren).
            </span>
            <select
              value={partnerId}
              onChange={(event) => setPartnerId(event.target.value)}
              className="block w-full border border-line bg-night px-3 py-1.5 text-ink"
            >
              <option value="">Ingen samordning (agerar själv)</option>
              {otherActors.map((actor) => (
                <option key={actor.id} value={actor.id}>
                  {actor.name}
                </option>
              ))}
            </select>
          </label>
          {partnerId ? (
            <p className="text-xs text-emerald-300">
              Kräver att{' '}
              <strong>
                {otherActors.find((actor) => String(actor.id) === partnerId)?.name}
              </strong>{' '}
              också väljer er innan handlingarna visas. Då kan spelledaren godkänna +1 om
              handlingarna drar åt samma håll – annars uteblir bonusen och glappet syns när draget
              avslöjas.
            </p>
          ) : (
            <p className="text-xs text-muted">
              Högst en aktör per drag. Väljer ni varandra i samma drag kan spelledaren godkänna +1
              för samordning i avgörandet.
            </p>
          )}
        </div>
      )}
      <div className="flex items-center gap-3">
        <MainAction form={formId} disabled={saving} status={status} hint={hint}>
          {submitLabel}
        </MainAction>
        {onCancel && (
          <Button secondary type="button" onClick={onCancel}>
            Avbryt
          </Button>
        )}
      </div>
    </form>
  )
}

export default ActionForm
