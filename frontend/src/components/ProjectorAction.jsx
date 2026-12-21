import { useCallback, useEffect, useRef, useState } from 'react'
import AnnouncedNumber from './AnnouncedNumber.jsx'
import CoordinationBadge from './CoordinationBadge.jsx'
import InterventionNote from './InterventionNote.jsx'
import Outcome from './Outcome.jsx'
import SupportingFacts from './SupportingFacts.jsx'

function showInMiddle(element) {
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  element?.scrollIntoView({ block: 'center', behavior: calm ? 'auto' : 'smooth' })
}

// En handling på projektorn eller i spelarvyn, bara för läsning. Servern skickar tomma texter
// tills spelledaren har avslöjat handlingarna.
// animate är true när handlingen avgjordes alldeles nyss. follow rullar sidan till utfallet.
// intervened är true när spelledaren har gjort ett ingrepp som gäller handlingen.
// onSettled(true) anropas när tärningarna har stannat.
function ProjectorAction({
  action,
  actors = [],
  turnActions = [],
  revealed = true,
  facts,
  animate,
  follow = false,
  intervened = false,
  onSettled,
}) {
  const [settled, setSettled] = useState(false) // true när tärningarna har stannat
  const outcome = useRef(null)
  const number = useRef(null)
  const announced = action.announced !== null

  // Ingen rullar på projektorn, så sidan visar själv siffran före slaget och det som avgörs.
  useEffect(() => {
    if (follow && animate) showInMiddle(outcome.current)
  }, [animate, follow])
  useEffect(() => {
    if (follow && announced) showInMiddle(number.current)
  }, [announced, follow])

  const handleSettled = useCallback(
    (value) => {
      setSettled(value)
      onSettled?.(value)
    },
    [onSettled],
  )

  if (!action.description) return <p className="text-lg text-muted">Har lagt sin handling.</p>

  const decided = action.success !== null
  const usedCards = action.capabilities.filter((card) => card.value > 0)
  const details = [
    ['Önskat resultat', action.desired_result],
    ['Argument för', action.pro_arguments],
    ['Motargument', action.counter_arguments],
    ['Förmågekort', usedCards.map((card) => card.name).join(', ')],
  ]

  return (
    <article className="space-y-3 border border-line bg-night/80 p-3">
      <p className="text-xl leading-snug whitespace-pre-line">{action.description}</p>
      <CoordinationBadge
        action={action}
        turnActions={turnActions}
        actors={actors}
        revealed={revealed}
      />
      {details.map(
        ([label, text]) =>
          text && (
            <div key={label}>
              <h4 className="font-mono text-sm text-accent">{label}</h4>
              <p className="whitespace-pre-line">{text}</p>
            </div>
          ),
      )}
      <SupportingFacts
        facts={facts.filter((fact) => action.supporting_fact_ids.includes(fact.id))}
      />
      {announced && (
        <div ref={number}>
          <AnnouncedNumber announced={action.announced} />
        </div>
      )}
      {intervened && <InterventionNote />}
      {decided && (
        <div ref={outcome}>
          <Outcome action={action} animate={animate} onSettled={handleSettled} />
        </div>
      )}
      {decided && action.narrative && (!animate || settled) && (
        <p className="text-lg whitespace-pre-line">{action.narrative}</p>
      )}
    </article>
  )
}

export default ProjectorAction
