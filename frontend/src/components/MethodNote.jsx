import { useEffect, useState } from 'react'
import { getDeck, updateScenario } from '../api.js'
import ConclusionsForm from './ConclusionsForm.jsx'

// Texten på bilden Metod och begränsningar. Standardtexten finns på servern, så den hämtas med leken.
function MethodNote({ scenarioId }) {
  const [text, setText] = useState(null) // null = inte hämtad än
  const [error, setError] = useState(null)

  useEffect(() => {
    getDeck(scenarioId)
      .then((deck) => setText(deck.method_note))
      .catch((err) => setError(err.message))
  }, [scenarioId])

  if (text === null) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar texten'}</p>
  }
  return (
    <>
      <ConclusionsForm
        label="Text på bilden"
        button="Spara metodtexten"
        conclusions={text}
        onSave={(note) => updateScenario(scenarioId, { method_note: note })}
      />
      <p className="mt-2 text-sm text-muted">
        Spara ett tomt fält om ni vill ha tillbaka standardtexten.
      </p>
    </>
  )
}

export default MethodNote
