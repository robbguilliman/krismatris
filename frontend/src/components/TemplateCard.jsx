import { useState } from 'react'
import { getTemplatePackage } from '../api.js'
import ActorNames from './ActorNames.jsx'
import AdvisorStats from './AdvisorStats.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import ExportScenario from './ExportScenario.jsx'
import MapPreview from './MapPreview.jsx'
import { MODES } from '../features.js'

// Vad platserna kallas på kartorna med färdiga koordinater.
const FIXED_WORDS = { blank: 'rutor', hex: 'hexagoner' }

// En mall på startsidan. Den spelas aldrig själv, utan varje start ger en ny omgång.
// onStart(key, { withMap, mode }): withMap är false när gruppen har en egen karta i rummet.
function TemplateCard({ template, runCount, onStart, onDelete }) {
  const { key, title, description, built_in: builtIn, intro, actors, zones } = template
  const hasMap = template.map_name !== null
  const zoneWord = FIXED_WORDS[template.map_template] ?? 'zoner'
  const [ownMap, setOwnMap] = useState(false)
  const [more, setMore] = useState(false) // gäller bara på mobil, annars syns allt
  const extra = more ? '' : 'max-md:hidden'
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

  return (
    <li className="space-y-3 border border-line bg-panel p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 font-mono text-sm">
        <p className="text-muted">{builtIn ? 'Inbyggd mall' : 'Egen mall'}</p>
        {intro && <p className="border border-accent px-2 text-accent">Intro</p>}
      </div>
      <div className="flex flex-wrap items-start gap-x-5 gap-y-3">
        <div className="min-w-0 flex-1 basis-72 space-y-3">
          <h3 className="font-mono text-2xl font-bold wrap-anywhere">{title}</h3>
          {description && <p className="line-clamp-3 wrap-anywhere text-muted">{description}</p>}
          {intro && <p className="text-sm">Börja här om ni inte har spelat förut.</p>}
          <p className={`font-mono text-sm text-accent ${extra}`}>
            {actors.length} aktörer ·{' '}
            {hasMap ? `Karta: ${template.map_name}, ${zones.length} ${zoneWord}` : 'Ingen karta'}
          </p>
          <div className={extra}>
            <ActorNames actors={actors} />
          </div>
        </div>
        {hasMap && (
          <div className={`w-44 shrink-0 ${extra}`}>
            <MapPreview mapTemplate={template.map_template} zones={zones} />
          </div>
        )}
      </div>
      {hasMap && (
        <label className={`flex items-center gap-2 border-t border-line pt-3 text-sm ${extra}`}>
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
        <div className={`flex flex-wrap items-center gap-3 ${extra}`}>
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
        <div className="md:hidden">
          <Button
            secondary
            type="button"
            aria-expanded={more}
            aria-label={`${more ? 'Mindre' : 'Mer'} om ${title}`}
            onClick={() => setMore(!more)}
          >
            {more ? 'Mindre ▴' : 'Mer ▾'}
          </Button>
        </div>
      </div>
      {runCount > 0 && (
        <div className={extra}>
          <AdvisorStats template={template} />
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </li>
  )
}

export default TemplateCard
