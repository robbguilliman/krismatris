import { useState } from 'react'
import Button from './Button.jsx'

// Knappen "Flytta markör" på en avgjord handling. Väljer markören, sedan klickar spelledaren
// på kartan. options är aktörens egna och neutrala markörer: { id, label, place }.
// picked är markören som är vald för just den här handlingen, eller undefined.
function MoveToken({ options, picked, onPick, onCancel }) {
  const [choosing, setChoosing] = useState(false)

  function handlePick(id) {
    setChoosing(false)
    onPick(id)
  }

  if (picked) {
    return (
      <div className="space-y-2">
        <p className="text-accent">Klicka på kartan där {picked.label} ska stå.</p>
        <Button secondary onClick={onCancel}>
          Avbryt flytten
        </Button>
      </div>
    )
  }

  if (!choosing) {
    return (
      <Button
        secondary
        onClick={() => (options.length === 1 ? handlePick(options[0].id) : setChoosing(true))}
      >
        Flytta markör
      </Button>
    )
  }

  return (
    <div className="space-y-2">
      <p>Vilken markör ska flyttas?</p>
      <div className="flex flex-wrap gap-2">
        {options.map(({ id, label, place }) => (
          <Button key={id} secondary onClick={() => handlePick(id)}>
            {label} ({place})
          </Button>
        ))}
        <Button secondary onClick={() => setChoosing(false)}>
          Avbryt
        </Button>
      </div>
    </div>
  )
}

export default MoveToken
