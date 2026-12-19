import { useEffect, useState } from 'react'
import { getMapTemplates } from '../api.js'
import Button from './Button.jsx'
import MapPicker from './MapPicker.jsx'
import ScenarioReview from './ScenarioReview.jsx'
import SectionTitle from './SectionTitle.jsx'
import { MODES } from '../features.js'
import { formatModifier } from './cardEffect.js'
import { fileName, saveFile } from './saveFile.js'

const INTRO =
  'Så har appen tolkat underlaget. Inget är sparat än. Stämmer något inte går ni tillbaka och ändrar texten.'

// Hur appen har tolkat underlaget, innan något sparas. preview kommer från backend.
// onPickMap(id) tolkar underlaget på en annan karta, null = ingen karta.
// onSave sparar mallen, och onEdit går tillbaka till texten.
function ImportReview({
  preview,
  busy,
  error,
  onPickMap,
  onSave,
  onEdit,
  title = 'Granska före import',
  intro = INTRO,
  editLabel = 'Tillbaka till underlaget',
}) {
  const [maps, setMaps] = useState([])
  const [picking, setPicking] = useState(false)
  const [mapError, setMapError] = useState(null)

  useEffect(() => {
    getMapTemplates()
      .then(setMaps)
      .catch((err) => setMapError(err.message))
  }, [])

  const { package: content, zones, places, map_chosen: mapChosen } = preview
  const hasMap = content.tokens.length > 0
  const mode = MODES.find(({ id }) => id === content.default_mode)
  const map = maps.find((template) => template.id === content.map_template)
  const suggested = maps.find((template) => template.id === preview.suggested_map)
  const colorOf = (name) => content.actors.find((actor) => actor.name === name)?.color

  // undefined = inget val än, null = ingen karta
  let chosenId
  if (mapChosen) chosenId = hasMap ? content.map_template : null

  const tokensOf = (name) =>
    content.tokens
      .filter((token) => token.actor === name)
      .map((token) => `${token.label} (${token.zone ?? 'utanför zonerna'})`)
      .join(', ')

  return (
    <div className="space-y-6">
      <div>
        <SectionTitle>{title}</SectionTitle>
        <p className="max-w-3xl">{intro}</p>
      </div>

      <ScenarioReview
        scenario={content}
        map={mapChosen && !hasMap ? null : mapChosen && map}
        zones={zones}
        tokens={content.tokens.map((token, index) => ({
          ...token,
          ...places[index],
          color: colorOf(token.actor),
        }))}
        actors={content.actors.map((actor) => ({
          ...actor,
          place:
            mapChosen && tokensOf(actor.name) && `Markörer: ${tokensOf(actor.name)}`,
        }))}
        afterMap={
          <div className="space-y-3">
            {!mapChosen && (
              <div className="border border-accent bg-accent/10 p-4">
                <p className="font-bold">Underlaget säger inte vilken karta ni vill ha. Välj en.</p>
                {suggested && (
                  <p>Platserna i underlaget finns på kartan {suggested.name}.</p>
                )}
              </div>
            )}
            {preview.moved_zones.length > 0 && (
              <p>
                Dessa zoner fick en ny plats, eftersom kartan inte har den gamla:{' '}
                <strong>{preview.moved_zones.join(', ')}</strong>.
              </p>
            )}
            {mapError && <p className="text-red-400">{mapError}</p>}
            {mapChosen && (
              <Button
                secondary
                type="button"
                aria-expanded={picking}
                onClick={() => setPicking(!picking)}
              >
                {picking ? 'Stäng kartvalet' : 'Byt karta'}
              </Button>
            )}
            {(picking || !mapChosen) && (
              <MapPicker maps={maps} value={chosenId} onChange={onPickMap} />
            )}
          </div>
        }
      />

      <section className="space-y-2">
        <SectionTitle as="h3">Läge</SectionTitle>
        <p>
          Förval: <strong>{mode.name}</strong>. {mode.text}
        </p>
        <p className="text-sm text-muted">Ni kan välja det andra läget varje gång ni startar.</p>
      </section>

      <section className="space-y-3">
        <SectionTitle as="h3">Kort, indikatorer och fakta</SectionTitle>
        <Part title="Händelsekort" items={content.event_cards}>
          {(card) => (
            <>
              <strong>{card.title}</strong> {card.text}{' '}
              {card.modifier !== 0 && (
                <span className="font-mono text-accent">
                  {card.actor ?? 'Alla aktörer'} {formatModifier(card.modifier)}
                </span>
              )}
            </>
          )}
        </Part>
        <Part title="Indikatorer" items={content.indicators}>
          {(indicator) => (
            <>
              <strong>{indicator.name}</strong> börjar på {indicator.start_value} av{' '}
              {indicator.max_value}. Högt värde är {indicator.higher_is_better ? 'bra' : 'dåligt'}.
            </>
          )}
        </Part>
        <Part title="Startfakta" items={content.start_facts}>
          {(fact) => fact}
        </Part>
        <Part
          title="AI-underlag och AI-kriterier"
          items={[content.ai_background, content.ai_criteria].filter(Boolean)}
        >
          {(text) => <span className="whitespace-pre-line">{text}</span>}
        </Part>
      </section>

      {error && (
        <div role="alert" className="border border-red-400 p-3 text-sm">
          <p className="font-bold text-red-400">Det gick inte:</p>
          <p className="wrap-anywhere whitespace-pre-line">{error}</p>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3 border-t border-line pt-5">
        <Button type="button" disabled={busy || !mapChosen} onClick={onSave}>
          Spara som mall
        </Button>
        <Button secondary type="button" disabled={busy} onClick={onEdit}>
          {editLabel}
        </Button>
        <Button
          secondary
          type="button"
          onClick={() => saveFile(fileName(content.title, 'txt'), preview.text, 'text/plain')}
        >
          Ladda ner som text
        </Button>
        {!mapChosen && <span className="text-sm text-muted">Välj karta först.</span>}
      </div>
      <p className="text-sm text-muted">
        Textfilen innehåller de dolda målen. Dela den inte med spelarna.
      </p>
    </div>
  )
}

// En rad med antalet, som går att öppna. Är det tomt syns det direkt.
function Part({ title, items, children }) {
  if (items.length === 0) return <p className="text-muted">{title}: inga</p>
  return (
    <details className="border border-line px-4 py-2">
      <summary className="cursor-pointer font-mono font-bold">
        {title}: {items.length}
      </summary>
      <ul className="mt-2 space-y-1 text-sm">
        {items.map((item, index) => (
          <li key={index} className="wrap-anywhere">
            {children(item)}
          </li>
        ))}
      </ul>
    </details>
  )
}

export default ImportReview
