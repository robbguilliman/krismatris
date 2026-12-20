import ActorFields from './ActorFields.jsx'
import { MAX_ACTORS, MIN_ACTORS, chosenActors, startZone, usedZones } from './setupDraft.js'

const COUNTS = Array.from({ length: MAX_ACTORS - MIN_ACTORS + 1 }, (_, i) => MIN_ACTORS + i)

// Först antalet aktörer, sedan en ruta för var och en.
// onChange tar emot de fält i utkastet som ska ändras.
function SetupActors({ draft, onChange }) {
  const zones = usedZones(draft)

  const setActor = (index, actor) =>
    onChange({ actors: draft.actors.map((old, i) => (i === index ? actor : old)) })

  return (
    <div className="space-y-6">
      <fieldset>
        <legend className="mb-2">Hur många aktörer deltar?</legend>
        <div className="flex flex-wrap gap-3">
          {COUNTS.map((count) => (
            <label
              key={count}
              className={`flex min-h-12 min-w-16 cursor-pointer items-center justify-center border px-5 font-mono text-xl font-bold has-focus-visible:outline-2 has-focus-visible:outline-accent ${
                draft.actorCount === count
                  ? 'border-accent bg-accent text-night'
                  : 'border-line hover:border-muted'
              }`}
            >
              <input
                type="radio"
                name="actorCount"
                className="sr-only"
                checked={draft.actorCount === count}
                onChange={() => onChange({ actorCount: count })}
              />
              {count}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        {chosenActors(draft).map((actor, index) => (
          <section
            key={index}
            aria-label={`Aktör ${index + 1}`}
            className="min-w-0 space-y-3 border border-l-6 border-line p-5"
            style={{ borderLeftColor: actor.color }}
          >
            <h3 className="font-mono text-lg font-bold">Aktör {index + 1}</h3>
            <ActorFields actor={actor} onChange={(changed) => setActor(index, changed)} />
            {zones.length > 0 && draft.tokens.some((token) => token.actor === index) && (
              <p className="text-sm text-muted">Markörerna på kartan ändras i steg 4.</p>
            )}
            {zones.length > 0 && !draft.tokens.some((token) => token.actor === index) && (
              <label className="block">
                <span className="text-sm text-muted">Börjar på kartan i</span>
                <select
                  value={startZone(actor, index, zones).slot}
                  onChange={(event) => setActor(index, { ...actor, start: event.target.value })}
                  className="mt-1 block w-full border border-line bg-night px-3 py-2"
                >
                  {zones.map((zone) => (
                    <option key={zone.slot} value={zone.slot}>
                      {zone.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </section>
        ))}
      </div>
    </div>
  )
}

export default SetupActors
