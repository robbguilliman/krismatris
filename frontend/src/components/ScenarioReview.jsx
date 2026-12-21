import CapabilityChip from './CapabilityChip.jsx'
import MapBackdrop from './MapBackdrop.jsx'
import SecretGoal from './SecretGoal.jsx'
import SectionTitle from './SectionTitle.jsx'
import Token from './Token.jsx'
import { capitalize } from './setupDraft.js'
import { zoneHint } from './zoneAt.js'

// Allt som ett spel startar med, samlat. Används både för ett nytt scenario och före en import.
// map är kartmallen, eller null för ingen karta. tokens är { label, x, y, confirmed, color }.
// actors har sina vanliga fält, och place som säger var aktören börjar.
// after* är det som ska stå sist i varje del, till exempel en länk för att ändra den.
function ScenarioReview({
  scenario,
  map,
  mapImageId = null,
  mapOverlay = 'none',
  zones,
  tokens,
  actors,
  afterScenario,
  afterMap,
  afterActors,
}) {
  const hasMap = Boolean(mapImageId || map)

  return (
    <div className="space-y-8">
      <section className="space-y-2">
        <SectionTitle as="h3">Scenario</SectionTitle>
        <p className="font-mono text-2xl font-bold wrap-anywhere">{scenario.title}</p>
        {scenario.question && <p className="wrap-anywhere">{scenario.question}</p>}
        {!scenario.question && <p className="wrap-anywhere">Ingen analysfråga</p>}
        {(scenario.timeScale || scenario.time_scale) && (
          <p className="text-sm wrap-anywhere">
            <strong className="font-mono text-accent">Tidsram:</strong>{' '}
            {scenario.timeScale || scenario.time_scale}
          </p>
        )}
        {scenario.background && (
          <p className="wrap-anywhere whitespace-pre-line text-muted">{scenario.background}</p>
        )}
        {afterScenario}
      </section>

      <section className="space-y-3">
        <SectionTitle as="h3">Karta</SectionTitle>
        {hasMap && (
          <div className="grid items-start gap-4 lg:grid-cols-[3fr_2fr]">
            <div className="@container relative overflow-hidden border border-line">
              <MapBackdrop
                mapTemplate={map?.id}
                mapImageId={mapImageId}
                mapOverlay={mapOverlay}
                zones={zones}
              />
              {tokens.map((token, index) => (
                <Token key={index} token={token} actor={token.color && { color: token.color }} />
              ))}
            </div>
            <div className="space-y-2">
              {mapImageId ? (
                <p>
                  Egen kartbild
                  {mapOverlay === 'blank' && ', rutnät A1 till H6'}
                  {mapOverlay === 'hex' && ', hexagonnät A1 till H6'}
                  {mapOverlay === 'none' && ', utan rutnät (fri placering)'}
                </p>
              ) : map.fixed ? (
                <p>{capitalize(map.name)}, A1 till H6</p>
              ) : (
                <ZoneNames zones={zones} />
              )}
              <p className="text-sm text-muted">
                Markörerna går att flytta fritt i spelet tills den första handlingen är sparad.
              </p>
            </div>
          </div>
        )}
        {!hasMap && (
          <>
            <p>Ingen karta i appen</p>
            {zones.length > 0 && <ZoneNames zones={zones} />}
          </>
        )}
        {afterMap}
      </section>

      <section className="space-y-3">
        <SectionTitle as="h3">{actors.length} aktörer</SectionTitle>
        <ul className="grid items-start gap-4 md:grid-cols-2">
          {actors.map((actor, index) => (
            <li
              key={index}
              className="min-w-0 space-y-2 border border-l-6 border-line p-4"
              style={{ '--actor': actor.color, borderLeftColor: actor.color }}
            >
              <h4 className="font-mono text-lg font-bold wrap-anywhere">{actor.name}</h4>
              <p className="wrap-anywhere text-muted">{actor.goal || 'Inget mål'}</p>
              {actor.place && <p className="text-sm wrap-anywhere">{actor.place}</p>}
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
        {afterActors}
      </section>
    </div>
  )
}

function ZoneNames({ zones }) {
  return (
    <ul className="space-y-1">
      {zones.map((zone) => (
        <li key={zone.slot} className="wrap-anywhere">
          <strong className="font-mono">{zone.name}</strong>{' '}
          <span className="text-muted">{zoneHint(zone)}</span>
        </li>
      ))}
    </ul>
  )
}

export default ScenarioReview
