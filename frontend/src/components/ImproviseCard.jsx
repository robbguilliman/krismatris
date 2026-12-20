import EventCardFields from './EventCardFields.jsx'

// Ett nytt händelsekort mitt i spelet. fields är { title, text, modifier, actorId }.
function ImproviseCard({ fields, actors, turnOpen, onChange }) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">
        Kortet dras direkt i det här draget.
        {!turnOpen && ' Draget har börjat avgöras, så kortet påverkar bara handlingarna som är kvar.'}
      </p>
      <EventCardFields
        card={fields}
        actorField="actorId"
        actors={actors.map(({ id, name }) => [id, name])}
        onChange={onChange}
      />
    </div>
  )
}

export default ImproviseCard
