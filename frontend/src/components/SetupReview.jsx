import MaterialReview from './MaterialReview.jsx'
import ScenarioReview from './ScenarioReview.jsx'
import { chosenActors, placeTokens, toPackage, usedZones } from './setupDraft.js'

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

// Granskningen av ett nytt scenario, innan det startar eller sparas som mall. Inget är sparat än.
function SetupReview({ draft }) {
  const tokens = placeTokens(draft)
  const tokensOf = (index) =>
    tokens
      .filter((token) => token.actor === index)
      .map((token) => `${token.label} (${token.zone ?? 'utanför zonerna'})`)
      .join(', ')

  return (
    <div className="space-y-8">
      <ScenarioReview
        scenario={draft}
        map={draft.map}
        mapImageId={draft.customMap ? draft.mapImageId : null}
        mapOverlay={draft.customMap ? draft.mapOverlay : 'none'}
        zones={usedZones(draft)}
        tokens={tokens.map((token) => ({ ...token, color: draft.actors[token.actor]?.color }))}
        actors={chosenActors(draft).map((actor, index) => ({
          ...actor,
          place: tokensOf(index) && `Markörer: ${tokensOf(index)}`,
        }))}
        afterScenario={<EditLink step={1} what="scenariot" />}
        afterMap={<EditLink step={2} what="kartan" />}
        afterActors={<EditLink step={3} what="aktörerna" />}
      />
      <MaterialReview
        content={toPackage(draft)}
        after={<EditLink step={4} what="detaljerna och markörerna" />}
      />
    </div>
  )
}

export default SetupReview
