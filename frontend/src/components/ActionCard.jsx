import { useState } from 'react'
import ActionForm from './ActionForm.jsx'
import AdjudicateForm from './AdjudicateForm.jsx'
import Button from './Button.jsx'
import CounterArguments from './CounterArguments.jsx'
import Narrative from './Narrative.jsx'
import Outcome from './Outcome.jsx'

// canAdjudicate är true när alla aktörer har lagt sina handlingar i draget.
// ability är aktörens förmåga om den finns kvar att använda, annars tom.
// cardEffect är händelsekortens sammanlagda effekt för aktören i draget.
// Utan onUpdate går kortet bara att läsa (i efterhandsanalysen).
function ActionCard({
  action,
  canAdjudicate = false,
  ability = '',
  cardEffect = 0,
  places,
  onUpdate,
  onAdjudicate,
}) {
  const [editing, setEditing] = useState(false)
  const adjudicated = action.roll !== null
  const [wasAdjudicated] = useState(adjudicated) // läget när kortet först visades

  async function handleSave(fields) {
    const saved = await onUpdate(action.id, fields)
    if (saved) setEditing(false)
    return saved
  }

  if (editing) {
    return (
      <ActionForm
        action={action}
        places={places}
        onSave={handleSave}
        onCancel={() => setEditing(false)}
      />
    )
  }

  const details = [
    ['Önskat resultat', action.desired_result],
    ['Argument för', action.pro_arguments],
  ]

  return (
    <article className="space-y-3 border border-line bg-night/80 p-3">
      <p className="text-lg leading-snug whitespace-pre-line">{action.description}</p>
      {details.map(
        ([label, text]) =>
          text && (
            <div key={label}>
              <h4 className="font-mono text-sm text-accent">{label}</h4>
              <p className="whitespace-pre-line">{text}</p>
            </div>
          ),
      )}
      <CounterArguments
        text={action.counter_arguments}
        onSave={
          onUpdate && canAdjudicate && !adjudicated
            ? (text) => onUpdate(action.id, { counter_arguments: text })
            : undefined
        }
      />
      {!adjudicated && !onUpdate && <p className="text-sm text-muted">Inte avgjord än.</p>}
      {!adjudicated && onUpdate && (
        <Button secondary onClick={() => setEditing(true)}>
          Redigera
        </Button>
      )}
      {!adjudicated && canAdjudicate && (
        <AdjudicateForm
          actionId={action.id}
          ability={ability}
          cardEffect={cardEffect}
          onAdjudicate={(strong) => onAdjudicate(action.id, strong)}
        />
      )}
      {adjudicated && (
        <>
          <Outcome action={action} animate={!wasAdjudicated} />
          <Narrative
            actionId={action.id}
            narrative={action.narrative}
            onSave={onUpdate && ((narrative) => onUpdate(action.id, { narrative }))}
          />
        </>
      )}
    </article>
  )
}

export default ActionCard
