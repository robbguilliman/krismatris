import { useState } from 'react'
import { getMapTemplates, getTemplatePackage } from '../api.js'
import ActorNames from './ActorNames.jsx'
import AdvisorStats from './AdvisorStats.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import ExportScenario from './ExportScenario.jsx'
import MapPreview from './MapPreview.jsx'
import { fromPackage, hasDraft, seedDraft } from './setupDraft.js'
import { MODES } from '../features.js'

// Vad platserna kallas på kartorna med färdiga koordinater.
const FIXED_WORDS = { blank: 'rutor', hex: 'hexagoner' }

// En mall på startsidan. Den spelas aldrig själv, utan varje start ger en ny omgång.
// Kortet visar kartan, titeln och frågan. Ett klick fäller ut resten (open), och onToggle säger till listan.
// onStart(key, { withMap, mode }): withMap är false när gruppen har en egen karta i rummet.
function TemplateCard({ template, runCount, open, onToggle, onStart, onDelete }) {
  const { key, title, description, built_in: builtIn, intro, actors, zones } = template
  const hasMap = template.map_name !== null
  const zoneWord = FIXED_WORDS[template.map_template] ?? 'zoner'
  const [ownMap, setOwnMap] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function run(change) {
    setError(null)
    setBusy(true)
    try {
      await change()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  // Anpassa gör en kopia. Redigera (bara egna mallar) ändrar mallen själv, se updateTemplate.
  async function openInSetup(editing) {
    if (
      hasDraft() &&
      !window.confirm(
        'Du har ett påbörjat utkast under Nytt scenario. Vill du ersätta det med den här mallen?',
      )
    ) {
      return
    }
    const [pkg, maps] = await Promise.all([getTemplatePackage(key), getMapTemplates()])
    const draft = fromPackage(pkg, maps, { copyTitle: builtIn, keepTitle: editing })
    seedDraft(editing ? { ...draft, editing: { key, title } } : draft)
    window.location.hash = '#/nytt/1'
  }

  return (
    <li className={`border bg-panel ${open ? 'border-accent' : 'border-line'}`}>
      {/* Knappen i rubriken täcker hela den här delen, så att det går att klicka var som helst. */}
      <div className="group relative">
        <div className="flex h-44 items-center justify-center overflow-hidden border-b border-line bg-night">
          {hasMap ? (
            <div className="w-52">
              <MapPreview
                mapTemplate={template.map_template}
                mapImageId={template.map_image_id}
                mapOverlay={template.map_overlay}
                zones={zones}
              />
            </div>
          ) : (
            <p className="font-mono text-sm text-muted">Ingen karta</p>
          )}
        </div>
        {(intro || !builtIn) && (
          <p className="absolute top-3 right-3 border border-accent bg-night px-2 font-mono text-sm text-accent">
            {intro ? 'Intro' : 'Egen mall'}
          </p>
        )}
        <div className="space-y-2 p-4">
          <h3 className="font-mono text-xl font-bold wrap-anywhere">
            <button
              type="button"
              aria-expanded={open}
              onClick={onToggle}
              className="cursor-pointer text-left group-hover:text-accent after:absolute after:inset-0"
            >
              {title}
            </button>
          </h3>
          {description && (
            <p className={`wrap-anywhere text-muted ${open ? '' : 'line-clamp-3 md:min-h-[3lh]'}`}>
              {description}
            </p>
          )}
          <p className="flex justify-between gap-3 font-mono text-sm text-accent">
            <span>{actors.length} aktörer</span>
            <span aria-hidden="true">{open ? 'Stäng ▴' : 'Välj ▾'}</span>
          </p>
        </div>
      </div>
      {/* Göms men finns kvar, så att kryssrutan behåller sitt val. */}
      <div hidden={!open} className="space-y-3 border-t border-line p-4">
        {intro && <p className="text-sm">Börja här om ni inte har spelat förut.</p>}
        <ActorNames actors={actors} />
        {hasMap && (
          <p className="font-mono text-sm text-accent">
            Karta: {template.map_name}
            {zones.length > 0 ? `, ${zones.length} ${zoneWord}` : ', fri placering'}
          </p>
        )}
      {hasMap && (
        <label className="flex items-center gap-2 border-t border-line pt-3 text-sm">
          <input
            type="checkbox"
            checked={ownMap}
            onChange={(event) => setOwnMap(event.target.checked)}
            className="size-4 accent-accent"
          />
          Vi har en egen karta. Spela utan karta i appen.
        </label>
      )}
      <div className={`flex flex-wrap items-center gap-3 ${hasMap ? '' : 'border-t border-line pt-3'}`}>
        {/* Mallens förval är den tydliga knappen. */}
        {MODES.map(({ id, playLabel, text }) => (
          <Button
            key={id}
            type="button"
            secondary={id !== template.default_mode}
            disabled={busy}
            title={text}
            onClick={() => run(() => onStart(key, { withMap: !ownMap, mode: id }))}
          >
            {playLabel}
            {id === template.default_mode && ' (förval)'}
          </Button>
        ))}
        <div className="flex flex-wrap items-center gap-3">
          {!builtIn && (
            <Button
              secondary
              type="button"
              disabled={busy}
              onClick={() => run(() => openInSetup(true))}
            >
              Redigera
            </Button>
          )}
          <Button
            secondary
            type="button"
            disabled={busy}
            onClick={() => run(() => openInSetup(false))}
          >
            Anpassa som eget scenario
          </Button>
          <ExportScenario label="Exportera mall" load={() => getTemplatePackage(key)} />
          {!builtIn && (
            <ConfirmButton
              label="Ta bort mall"
              confirmLabel="Ja, ta bort"
              note={runCount > 0 ? 'Omgångarna som är startade från mallen finns kvar.' : undefined}
              onConfirm={() => run(() => onDelete(key))}
            />
          )}
        </div>
      </div>
      {runCount > 0 && <AdvisorStats template={template} />}
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
      </div>
    </li>
  )
}

export default TemplateCard
