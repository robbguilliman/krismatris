const INPUT = 'w-full min-w-0 border border-line bg-night px-3 py-2'

// Namnge platserna på den valda kartan. zones är { slot, place, name, supports }, där place är
// platsens eget namn på kartmallen. En tom rad tar bort zonen.
function ZoneFields({ zones, onChange }) {
  const setField = (slot, field, value) =>
    onChange(zones.map((zone) => (zone.slot === slot ? { ...zone, [field]: value } : zone)))

  return (
    <fieldset className="space-y-2 border border-line p-4">
      <legend className="px-2">Zoner på kartan</legend>
      <p className="text-sm text-muted">
        Byt namnen så att de passar scenariot. Lämna namnet tomt för att ta bort en zon. Minst tre
        behövs.
      </p>
      {zones.map(({ slot, place, name, supports }) => (
        <div key={slot} className="grid gap-2 sm:grid-cols-[8rem_1fr_1fr] sm:items-center">
          <span className="font-mono text-sm text-accent">{place}</span>
          <input
            aria-label={`Zonens namn, ${place}`}
            className={INPUT}
            value={name}
            maxLength={30}
            placeholder="Används inte"
            onChange={(event) => setField(slot, 'name', event.target.value)}
          />
          <input
            aria-label={`Stöder argument om, ${place}`}
            className={INPUT}
            value={supports}
            maxLength={100}
            placeholder="Stöder argument om …"
            onChange={(event) => setField(slot, 'supports', event.target.value)}
          />
        </div>
      ))}
    </fieldset>
  )
}

export default ZoneFields
