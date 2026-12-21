import { useEffect, useState } from 'react'
import { getMapTemplates } from '../api.js'
import Button from './Button.jsx'
import CustomMapUpload from './CustomMapUpload.jsx' // agy: egen kartbild vid import
import MapPicker from './MapPicker.jsx'
import MaterialReview from './MaterialReview.jsx'
import ScenarioReview from './ScenarioReview.jsx'
import SectionTitle from './SectionTitle.jsx'
import { MODES } from '../features.js'
import { fileName, saveFile } from './saveFile.js'

// Hur appen har tolkat underlaget, innan något sparas. preview kommer från backend.
// onPickMap(id) tolkar underlaget på en annan karta, null = ingen karta.
// onSave sparar mallen, och onEdit går tillbaka till texten.
function ImportReview({
  preview,
  customMap = null,
  busy,
  error,
  onPickMap,
  onCustomMap,
  onSave,
  onEdit,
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

  // undefined = inget val än, 'custom' = egen kartbild, null = ingen karta
  let chosenId
  if (customMap) chosenId = 'custom'
  else if (mapChosen) chosenId = hasMap ? content.map_template : null
  const needsCustomImage = Boolean(customMap && !customMap.imageId)
  const shownTokens =
    customMap?.imageId && customMap.overlay === 'none'
      ? content.actors.map((actor, index) => ({
          label: actor.name.slice(0, 40),
          actor: actor.name,
          x: 18 + index * 12,
          y: index % 2 === 0 ? 32 : 64,
          confirmed: true,
          color: actor.color,
        }))
      : content.tokens.map((token, index) => ({
          ...token,
          ...places[index],
          color: colorOf(token.actor),
        }))

  const tokensOf = (name) =>
    content.tokens
      .filter((token) => token.actor === name)
      .map((token) => `${token.label} (${token.zone ?? 'utanför zonerna'})`)
      .join(', ')

  return (
    <div className="space-y-6">
      <div>
        <SectionTitle>Granska före import</SectionTitle>
        <p className="max-w-3xl">
          Så har appen tolkat underlaget. Inget är sparat än. Stämmer något inte går ni tillbaka och
          ändrar texten.
        </p>
      </div>

      <ScenarioReview
        scenario={content}
        map={customMap ? null : mapChosen && !hasMap ? null : mapChosen && map}
        mapImageId={customMap?.imageId ?? null}
        mapOverlay={customMap?.overlay ?? 'none'}
        zones={customMap?.overlay === 'none' ? [] : zones}
        tokens={shownTokens}
        actors={content.actors.map((actor) => ({
          ...actor,
          place:
            !customMap && mapChosen && tokensOf(actor.name) && `Markörer: ${tokensOf(actor.name)}`,
        }))}
        afterMap={
          <div className="space-y-3">
            {!mapChosen && !customMap && (
              <div className="border border-accent bg-accent/10 p-4">
                <p className="font-bold">Underlaget säger inte vilken karta ni vill ha. Välj en.</p>
                {suggested && (
                  <p>Platserna i underlaget finns på kartan {suggested.name}.</p>
                )}
              </div>
            )}
            {preview.moved_zones.length > 0 && !customMap && (
              <p>
                Dessa zoner fick en ny plats, eftersom kartan inte har den gamla:{' '}
                <strong>{preview.moved_zones.join(', ')}</strong>.
              </p>
            )}
            {mapError && <p className="text-red-400">{mapError}</p>}
            {(mapChosen || customMap) && (
              <Button
                secondary
                type="button"
                aria-expanded={picking}
                onClick={() => setPicking(!picking)}
              >
                {picking ? 'Stäng kartvalet' : 'Byt karta'}
              </Button>
            )}
            {(picking || !mapChosen || needsCustomImage) && (
              <>
                <MapPicker maps={maps} allowCustom value={chosenId} onChange={onPickMap} />
                {customMap && onCustomMap && (
                  <CustomMapUpload
                    imageId={customMap.imageId}
                    overlay={customMap.overlay}
                    zones={customMap.overlay === 'none' ? [] : zones}
                    onChange={onCustomMap}
                  />
                )}
              </>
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

      <MaterialReview content={content} />

      {error && (
        <div role="alert" className="border border-red-400 p-3 text-sm">
          <p className="font-bold text-red-400">Det gick inte:</p>
          <p className="wrap-anywhere whitespace-pre-line">{error}</p>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3 border-t border-line pt-5">
        <Button type="button" disabled={busy || (!mapChosen && !customMap) || needsCustomImage} onClick={onSave}>
          Spara som mall
        </Button>
        <Button secondary type="button" disabled={busy} onClick={onEdit}>
          Tillbaka till underlaget
        </Button>
        <Button
          secondary
          type="button"
          onClick={() => saveFile(fileName(content.title, 'txt'), preview.text, 'text/plain')}
        >
          Ladda ner som text
        </Button>
        {!mapChosen && !customMap && <span className="text-sm text-muted">Välj karta först.</span>}
        {needsCustomImage && <span className="text-sm text-muted">Ladda upp en egen kartbild först.</span>}
      </div>
      <p className="text-sm text-muted">
        Textfilen innehåller de dolda målen. Dela den inte med spelarna.
      </p>
    </div>
  )
}

export default ImportReview
