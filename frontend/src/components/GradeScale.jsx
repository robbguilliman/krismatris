import { formatModifier } from './cardEffect.js'
import { diceTargetForGrade, OUTCOME_GRADES } from './modifier.js'

// agy: Visar hur graderat utfall räknas ut i fullt läge (2T6 + modifierare -> fem nivåer).
// När modifier anges visas även exakt vilka tärningssummor (2–12) som ger respektive nivå.
// compact används i AnnouncedNumber (projektor och spelarvy). collapsible i AdjudicateForm.
function GradeScale({ modifier = null, compact = false, collapsible = false }) {
  const hasModifier = modifier !== null

  if (compact) {
    return (
      <div className="mt-2 border-t border-accent/30 pt-2 text-xs text-muted">
        <p className="font-mono text-ink">
          Graderat utfall (2T6 {hasModifier ? `${formatModifier(modifier)} = summa` : '+ modifierare'}
          ):
        </p>
        <ul className="mt-1 flex flex-wrap gap-x-3 gap-y-1 font-mono">
          {OUTCOME_GRADES.map((grade) => {
            const dice = hasModifier ? diceTargetForGrade(grade, modifier) : null
            return (
              <li key={grade.id}>
                <span className="text-ink">{grade.range}</span> {grade.label.toLowerCase()}
                {dice !== null && (
                  <span className="text-accent"> ({dice === '–' ? 'ej möjlig' : `2T6: ${dice}`})</span>
                )}
              </li>
            )
          })}
        </ul>
      </div>
    )
  }

  const content = (
    <div className="space-y-2 text-xs">
      <p className="text-muted">
        Lägg ihop slaget på två tärningar (2–12) med modifieraren (−3 till +3). 7 eller mer lyckas
        alltid, men marginalen styr graden. Vid avgörande utan tärning visas bara Lyckad eller
        Misslyckad.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-line font-mono text-muted">
              <th className="py-1 pr-3">Summa</th>
              {hasModifier && (
                <th className="py-1 pr-3">2T6 ({formatModifier(modifier)})</th>
              )}
              <th className="py-1 pr-3">Utfall</th>
              <th className="py-1">Betydelse</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line/60">
            {OUTCOME_GRADES.map((grade) => (
              <tr key={grade.id}>
                <td className="py-1 pr-3 font-mono whitespace-nowrap text-ink">{grade.range}</td>
                {hasModifier && (
                  <td className="py-1 pr-3 font-mono whitespace-nowrap text-accent">
                    {diceTargetForGrade(grade, modifier)}
                  </td>
                )}
                <td className="py-1 pr-3 font-mono font-bold whitespace-nowrap">{grade.label}</td>
                <td className="py-1 text-muted">{grade.hint}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )

  if (collapsible) {
    return (
      <details className="border border-line bg-night/60 px-3 py-2">
        <summary className="cursor-pointer font-mono text-xs text-accent">
          Så räknas graderat utfall (5 nivåer
          {hasModifier ? `, med ${formatModifier(modifier)} just nu` : ''})
        </summary>
        <div className="mt-2">{content}</div>
      </details>
    )
  }

  return content
}

export default GradeScale
