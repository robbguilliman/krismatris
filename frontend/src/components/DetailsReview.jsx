import { useState } from 'react'
import { importScenario, previewImport, startTemplate } from '../api.js'
import { formatKr } from '../aiContext.js'
import Button from './Button.jsx'
import ImportReview from './ImportReview.jsx'

// Granskningen av det som AI:n har skapat. Sparas som en mall, precis som en import.
// details är { preview, cost }. onSaved anropas när mallen finns, och onEdit går till utkastet.
function DetailsReview({ details, onSaved, onEdit }) {
  const [preview, setPreview] = useState(details.preview)
  const [template, setTemplate] = useState(null) // mallen när den är sparad
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function run(work) {
    setBusy(true)
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  const asFile = (content) => new Blob([JSON.stringify(content)])

  if (template) {
    return (
      <div role="status" className="space-y-4">
        <p>
          Mallen <strong>{template.title}</strong> är sparad. Den finns på startsidan och går att
          spela flera gånger.
        </p>
        {error && <p className="text-red-400">{error}</p>}
        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            disabled={busy}
            onClick={() =>
              run(async () => {
                const game = await startTemplate(template.key)
                window.location.replace(`#/scenarios/${game.id}`)
              })
            }
          >
            Starta spelet
          </Button>
          <Button
            secondary
            type="button"
            onClick={() => {
              window.location.hash = '#/'
            }}
          >
            Till startsidan
          </Button>
        </div>
      </div>
    )
  }

  return (
    <ImportReview
      preview={preview}
      busy={busy}
      error={error}
      title="Granska AI:ns förslag"
      editLabel="Tillbaka till utkastet"
      intro={`Inget är sparat än. Läs igenom allt, AI:n kan ha fel. Vill ni ändra något laddar ni ner texten, ändrar i den och importerar den på startsidan. Förslaget kostade ${formatKr(details.cost)}.`}
      // Utgår alltid från förslaget, så att inget går förlorat när man provar flera kartor.
      onPickMap={(id) =>
        run(async () => setPreview(await previewImport(asFile(details.preview.package), id)))
      }
      onSave={() =>
        run(async () => {
          setTemplate(await importScenario(asFile(preview.package)))
          onSaved()
        })
      }
      onEdit={onEdit}
    />
  )
}

export default DetailsReview
