import CapabilityChip from './CapabilityChip.jsx'
import SecretGoal from './SecretGoal.jsx'
import SectionTitle from './SectionTitle.jsx'
import Token from './Token.jsx'
import { MAP_DRAWINGS } from './mapDrawings.js'
import { capitalize, chosenActors, placeActors, usedZones } from './setupDraft.js'
import { zoneHint } from './zoneAt.js'

function EditLink({ step, what }) {
  return (
    <a
      href={`#/nytt/${step}`}
      className="font-mono text-sm text-accent underline underline-offset-4 hover:text-white"
    >
      Ändra {what}
    </a>
  )
}

// Allt som spelet startar med, samlat. Inget är sparat än.
function SetupReview({ draft }) {
  const zones = usedZones(draft)
  const places = placeActors(draft)
  const Drawing = draft.map && MAP_DRAWINGS[draft.map.id]

  return (
    <div className="space-y-8">
      <section className="space-y-2">
        <SectionTitle as="h3">Scenario</SectionTitle>
        <p className="font-mono text-2xl font-bold wrap-anywhere">{draft.title}</p>
        <p className="wrap-anywhere">{draft.question || 'Ingen analysfråga'}</p>
        {draft.background && (
          <p className="wrap-anywhere whitespace-pre-line text-muted">{draft.background}</p>
        )}
        <EditLink step={1} what="scenariot" />
      </section>

      <section className="space-y-3">
        <SectionTitle as="h3">Karta</SectionTitle>
        {Drawing ? (
          <div className="grid items-start gap-4 lg:grid-cols-[3fr_2fr]">
            <div className="relative overflow-hidden border border-line">
              <Drawing zones={zones} />
              {places.map((place, index) => (
                <Token
                  key={index}
                  token={{ ...place, confirmed: true }}
                  actor={draft.actors[index]}
                />
              ))}
            </div>
            <div className="space-y-2">
              {draft.map.fixed ? (
                <p>{capitalize(draft.map.name)}, A1 till H6</p>
              ) : (
                <ul className="space-y-1">
                  {zones.map((zone) => (
                    <li key={zone.slot} className="wrap-anywhere">
                      <strong className="font-mono">{zone.name}</strong>{' '}
                      <span className="text-muted">{zoneHint(zone)}</span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="text-sm text-muted">
                Markörerna går att flytta fritt i spelet tills den första handlingen är sparad.
              </p>
            </div>
          </div>
        ) : (
          <p>Ingen karta i appen</p>
        )}
        <EditLink step={2} what="kartan" />
      </section>

      <section className="space-y-3">
        <SectionTitle as="h3">{draft.actorCount} aktörer</SectionTitle>
        <ul className="grid items-start gap-4 md:grid-cols-2">
          {chosenActors(draft).map((actor, index) => (
            <li
              key={index}
              className="min-w-0 space-y-2 border border-l-6 border-line p-4"
              style={{ '--actor': actor.color, borderLeftColor: actor.color }}
            >
              <h4 className="font-mono text-lg font-bold wrap-anywhere">{actor.name}</h4>
              <p className="wrap-anywhere text-muted">{actor.goal || 'Inget mål'}</p>
              {places[index] && <p className="text-sm">Börjar i {places[index].zone.name}</p>}
              {actor.capabilities.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {actor.capabilities.map((card, i) => (
                    <CapabilityChip key={i} card={card} showValue />
                  ))}
                </div>
              )}
              {actor.secret_goal.trim() && <SecretGoal goal={actor.secret_goal} />}
            </li>
          ))}
        </ul>
        <EditLink step={3} what="aktörerna" />
      </section>
    </div>
  )
}

export default SetupReview
