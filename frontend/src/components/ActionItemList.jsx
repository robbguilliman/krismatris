import { useState } from 'react'
import { createActionItem, deleteActionItem, getActionItemsFile, updateActionItem } from '../api.js'
import ActionItemForm from './ActionItemForm.jsx'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import { fileName, saveFile } from './saveFile.js'

const LINK = 'text-sm text-accent underline underline-offset-4'

const DEFAULT_API = {
  create: createActionItem,
  update: updateActionItem,
  remove: deleteActionItem,
}

// Åtgärdslistan, den viktigaste först. onChange gör en ändring och hämtar rapporten på nytt.
function ActionItemList({ report, onChange, api = DEFAULT_API, canDownload = true }) {
  const { scenario, action_items: items } = report
  const [open, setOpen] = useState(null) // 'ny', id:t på åtgärden som ändras, eller null
  const [error, setError] = useState(null)
  const turns = Array.from({ length: scenario.current_turn }, (_, index) => index + 1)
  const close = () => setOpen(null)

  async function run(work) {
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    }
  }

  const download = () =>
    run(async () => {
      const file = await getActionItemsFile(scenario.id)
      saveFile(fileName(`${scenario.title} åtgärder`, 'csv'), file, file.type)
    })

  return (
    <div className="panel space-y-4 p-5">
      {items.length === 0 && (
        <p>
          Inga åtgärder än. Klicka på Gör till åtgärd vid en lärdom, eller skriv en egen.
        </p>
      )}
      <ul className="space-y-4">
        {items.map((item) => (
          <li key={item.id} className="border-l-2 border-line pl-4 wrap-anywhere">
            {open === item.id ? (
              <ActionItemForm
                item={item}
                turns={turns}
                onSave={(fields) => onChange(() => api.update(item.id, fields))}
                onClose={close}
              />
            ) : (
              <>
                <p className="text-lg leading-snug">{item.text}</p>
                <p className="text-sm">
                  <strong className={item.priority === 'hög' ? 'text-accent' : ''}>
                    Prioritet: {item.priority}
                  </strong>
                  {' · '}Ansvarig: {item.owner_role}
                  {item.turns.length > 0 && ` · Drag ${item.turns.join(', ')}`}
                </p>
                {item.lesson && <p className="text-sm text-muted">Bygger på: {item.lesson}</p>}
                {item.from_ai && (
                  <p className="text-sm text-muted">
                    Förslag från AI-analysen, godkänt av spelledaren
                  </p>
                )}
                <div className="mt-1 flex flex-wrap items-center gap-4">
                  <button type="button" className={LINK} onClick={() => setOpen(item.id)}>
                    Ändra
                  </button>
                  <ConfirmButton
                    label="Ta bort"
                    confirmLabel="Ja, ta bort"
                    onConfirm={() => run(() => onChange(() => api.remove(item.id)))}
                  />
                </div>
              </>
            )}
          </li>
        ))}
      </ul>
      {open === 'ny' && (
        <ActionItemForm
          turns={turns}
          onSave={(fields) => onChange(() => api.create(scenario.id, fields))}
          onClose={close}
        />
      )}
      <div className="flex flex-wrap items-center gap-3">
        {open !== 'ny' && (
          <Button secondary type="button" onClick={() => setOpen('ny')}>
            Ny åtgärd
          </Button>
        )}
        {canDownload && items.length > 0 && (
          <Button secondary type="button" onClick={download}>
            Ladda ner listan (CSV)
          </Button>
        )}
      </div>
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default ActionItemList
