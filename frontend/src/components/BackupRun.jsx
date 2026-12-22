import { useState } from 'react'
import { getRunBackup } from '../api.js'
import Button from './Button.jsx'
import { fileName, saveFile } from './saveFile.js'

// Laddar ner en fullständig säkerhetskopia av en spelad omgång (alla drag, logg och analys, utan
// åtkomstkoder). compact används i kortens länklist på startsidan.
function BackupRun({ scenarioId, label = 'Säkerhetskopiera omgång', compact = false }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function handleDownload() {
    setBusy(true)
    setError(null)
    try {
      const backup = await getRunBackup(scenarioId)
      const json = `${JSON.stringify(backup, null, 2)}\n`
      saveFile(fileName(`${backup.scenario.title}-omgang`, 'json'), json, 'application/json')
      setAsking(false)
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  if (!asking) {
    if (compact) {
      return (
        <button
          type="button"
          onClick={() => setAsking(true)}
          className="cursor-pointer font-normal text-muted hover:text-white"
        >
          {label}
        </button>
      )
    }
    return (
      <Button secondary type="button" onClick={() => setAsking(true)}>
        {label}
      </Button>
    )
  }

  return (
    <div className="flex flex-wrap items-center gap-3 font-normal">
      <p className="text-sm text-muted">
        Filen innehåller hela omgången, dolda mål och anteckningar – dela den inte med spelarna.
        Inga spelarlänkar följer med.
      </p>
      <Button secondary type="button" disabled={busy} onClick={handleDownload}>
        {busy ? 'Hämtar...' : 'Ladda ner kopia'}
      </Button>
      <Button
        secondary
        type="button"
        disabled={busy}
        onClick={() => {
          setAsking(false)
          setError(null)
        }}
      >
        Avbryt
      </Button>
      {error && (
        <p role="alert" className="basis-full text-sm wrap-anywhere text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default BackupRun
