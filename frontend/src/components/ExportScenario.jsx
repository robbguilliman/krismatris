import { useState } from 'react'
import { getPackage } from '../api.js'
import Button from './Button.jsx'

// "Stormen över Västerö" blir stormen-över-västerö.json.
const fileName = (title) =>
  `${title.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '') || 'scenario'}.json`

function saveFile(name, content) {
  const url = URL.createObjectURL(new Blob([content], { type: 'application/json' }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  URL.revokeObjectURL(url)
}

// Sparar scenariots startläge som en fil. Varningen visas före nedladdningen.
function ExportScenario({ scenario }) {
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState(null)

  if (!asking) {
    return (
      <Button secondary type="button" onClick={() => setAsking(true)}>
        Exportera scenario
      </Button>
    )
  }

  async function handleExport() {
    setError(null)
    try {
      const content = await getPackage(scenario.id)
      saveFile(fileName(scenario.title), `${JSON.stringify(content, null, 2)}\n`)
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
