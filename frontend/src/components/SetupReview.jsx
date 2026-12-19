import ScenarioReview from './ScenarioReview.jsx'
import { chosenActors, placeActors, usedZones } from './setupDraft.js'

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

// Granskningen av ett nytt scenario, innan spelet startar. Inget är sparat än.
function SetupReview({ draft }) {
  const places = placeActors(draft)

  return (
    <ScenarioReview
      scenario={draft}
      map={draft.map}
      zones={usedZones(draft)}
      tokens={places.map((place, index) => ({
        ...place,
        confirmed: true,
        color: draft.actors[index].color,
      }))}
      actors={chosenActors(draft).map((actor, index) => ({
        ...actor,
        place: places[index] && `Börjar i ${places[index].zone.name}`,
      }))}
      afterScenario={<EditLink step={1} what="scenariot" />}
      afterMap={<EditLink step={2} what="kartan" />}
      afterActors={<EditLink step={3} what="aktörerna" />}
    />
  )
}

export default SetupReview
