// Vad varje plats är bra för. active är zonen som en markör just nu dras över.
function ZoneList({ zones, active }) {
  return (
    <div className="space-y-2 border-t border-line px-4 py-3 text-sm">
      <p>
        Rätt plats är ett konkret argument. Kartan ger inga automatiska plus, spelledaren bedömer.
      </p>
      <ul>
        {zones.map((zone) => (
          <li
            key={zone.name}
            className={`px-2 py-0.5 ${zone === active ? 'bg-accent text-night' : 'text-muted'}`}
          >
            <span className="font-mono font-bold">{zone.name}:</span> stöder argument om{' '}
            {zone.supports}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default ZoneList
