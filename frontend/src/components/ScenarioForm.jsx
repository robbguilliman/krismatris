import { useEffect, useRef, useState } from 'react'
import { createScenario, getMapTemplates } from '../api.js'
import Button from './Button.jsx'
import MapPicker from './MapPicker.jsx'
import SectionTitle from './SectionTitle.jsx'
import TextField from './TextField.jsx'
import ZoneFields from './ZoneFields.jsx'

// Zonerna får platsernas namn från början, till exempel Hamnen.
const zonesOf = (map) =>
  !map || map.fixed
    ? []
    : map.slots.map(({ slot, label }) => ({
        slot,
        place: label,
        name: label[0].toUpperCase() + label.slice(1),
        supports: '',
      }))

// focusCount ökar varje gång någon trycker på "Nytt scenario". Då hamnar man i Titel.
function ScenarioForm({ focusCount, onCancel }) {
  const [title, setTitle] = useState('')
  const [background, setBackground] = useState('')
  const [question, setQuestion] = useState('')
  const [maps, setMaps] = useState([])
  const [mapId, setMapId] = useState(null) // null = ingen karta i appen
  const [zones, setZones] = useState([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const formRef = useRef(null)

  useEffect(() => {
    formRef.current.scrollIntoView({ block: 'nearest' })
    formRef.current.querySelector('input').focus()
  }, [focusCount])

  useEffect(() => {
    getMapTemplates()
      .then(setMaps)
      .catch((err) => setError(err.message))
  }, [])

  function handleMap(id) {
    setMapId(id)
    setZones(zonesOf(maps.find((map) => map.id === id)))
  }

  async function handleSubmit(event) {
    event.preventDefault() // hindrar webbläsaren från att ladda om sidan
    setSaving(true)
    setError(null)
    try {
      const scenario = await createScenario({
        title,
        background,
        question,
        map_template: mapId,
        zones: zones
          .filter((zone) => zone.name.trim())
          .map(({ slot, name, supports }) => ({ slot, name, supports })),
      })
      window.location.hash = `#/scenarios/${scenario.id}` // öppna det nya scenariot
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  return (
    <form ref={formRef} onSubmit={handleSubmit} className="panel space-y-3 p-6">
      <SectionTitle>Nytt scenario</SectionTitle>
      <TextField
        label="Titel"
        value={title}
        onChange={setTitle}
        placeholder="Till exempel: Värmebölja i storstaden"
        required
      />
      <TextField
        label="Bakgrund"
        value={background}
        onChange={setBackground}
        placeholder="Vad har hänt? Var, när och vilka berörs?"
        multiline
      />
      <TextField
        label="Analysfråga"
        value={question}
        onChange={setQuestion}
        placeholder="Hur påverkas … när …?"
        multiline
      />
      <MapPicker maps={maps} value={mapId} onChange={handleMap} />
      {mapId === 'blank' && (
        <p className="text-sm text-muted">
          Rutorna heter A1 till H6, så att ni kan säga var något är. Ni bestämmer själva vad platserna
          betyder.
        </p>
      )}
      {zones.length > 0 && <ZoneFields zones={zones} onChange={setZones} />}
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={saving}>Skapa scenario</Button>
        <Button secondary type="button" onClick={onCancel}>
          Avbryt
        </Button>
      </div>
      {error && <p role="alert" className="whitespace-pre-line text-red-400">{error}</p>}
      <p className="text-sm text-muted">
        Efter att scenariot skapats lägger ni till 2–4 aktörer med mål och färg. Har ni valt en karta
        får varje aktör en egen markör. Kartan går inte att byta efteråt.
      </p>
    </form>
  )
}

export default ScenarioForm
