import { useState } from 'react'
import Button from './Button.jsx'
import { fileName, saveFile } from './saveFile.js'

// Sparar startläget som en fil. Varningen visas före nedladdningen. load hämtar innehållet.
function ExportScenario({ label = 'Exportera scenario', load }) {
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState(null)

  if (!asking) {
    return (
      <Button secondary type="button" onClick={() => setAsking(true)}>
        {label}
      </Button>
    )
  }

  async function handleExport() {
    setError(null)
    try {
      const content = await load()
      const json = `${JSON.stringify(content, null, 2)}\n`
      saveFile(fileName(content.title, 'json'), json, 'application/json')
      setAsking(false)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <p className="text-sm">
        Filen innehåller dolda mål – dela den inte med spelarna. Den beskriver startläget, inte
        det som har spelats.
      </p>
      <Button secondary type="button" onClick={handleExport}>
        Ladda ner fil
      </Button>
      <Button
        secondary
        type="button"
        onClick={() => {
          setAsking(false)
          setError(null)
        }}
      >
        Avbryt
      </Button>
      {error && (
        <p role="alert" className="basis-full text-sm wrap-anywhere whitespace-pre-line text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default ExportScenario
