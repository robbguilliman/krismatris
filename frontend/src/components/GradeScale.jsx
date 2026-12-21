import { formatModifier } from './cardEffect.js'
import { diceTargetForGrade, OUTCOME_GRADES } from './modifier.js'

// Samma fem nivåer från sämst till bäst för vågräta översikter (vänster till höger).
const LOW_TO_HIGH = [...OUTCOME_GRADES].reverse()

// agy: Visar hur graderat utfall räknas ut och påverkar spelet i fullt läge (2T6 + modifierare).
// - strip: alltid synlig 5-stegsrad (AdjudicateForm och Projector). Med showGuide läggs en utfällbar
//   förklaring till under raden.
// - compact: tät variant inne i AnnouncedNumber före egna tärningar.
// - standard (utan strip/compact): full förklaring + tabell inne i Så spelar ni.
function GradeScale({
  modifier = null,
  strip = false,
  showGuide = false,
  compact = false,
  forPlayer = false,
}) {
  const hasModifier = modifier !== null

  const table = (
    <div className="space-y-2 text-xs">
      <p className="text-muted">
        {forPlayer
          ? 'Slutsumman är två tärningar (2–12) plus modifieraren (−3 till +3). 7 eller mer lyckas fortfarande, men marginalen styr om ni får en bieffekt, ett bakslag eller en extra fördel. Starka argument skyddar mot Bakslag och öppnar för Klar framgång.'
          : 'Slutsumman är två tärningar (2–12) plus modifieraren (−3 till +3). 7 eller mer räknas fortfarande som lyckad i spelets regler (t.ex. för att skapa lägesfakta), men nivån styr hur du berättar utfallet och om du ändrar indikatorer eller läget. Avgör du utan tärning visas bara Lyckad eller Misslyckad.'}
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-line font-mono text-muted">
              <th className="py-1 pr-3">Summa</th>
              {hasModifier && <th className="py-1 pr-3">2T6 ({formatModifier(modifier)})</th>}
              <th className="py-1 pr-3">Utfall</th>
              <th className="py-1">Hur det påverkar spelet</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line/60">
            {OUTCOME_GRADES.map((grade) => (
              <tr key={grade.id}>
                <td className="py-1.5 pr-3 font-mono whitespace-nowrap text-ink">{grade.range}</td>
                {hasModifier && (
                  <td className="py-1.5 pr-3 font-mono whitespace-nowrap text-accent">
                    {diceTargetForGrade(grade, modifier)}
                  </td>
                )}
                <td className="py-1.5 pr-3 font-mono font-bold whitespace-nowrap">{grade.label}</td>
                <td className="py-1.5 text-muted">{grade.impact}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )

  if (compact || strip) {
    return (
      <div
        className={
          compact
            ? 'mt-2 border-t border-accent/30 pt-2'
            : 'border border-line bg-night/60 px-3 py-2'
        }
      >
        <p className="font-mono text-xs text-muted">
          <strong className="text-ink">Graderat utfall</strong> (2T6{' '}
          {hasModifier ? `${formatModifier(modifier)}` : '+ modifierare'} → summa, 7+ lyckas):
        </p>
        <ul className="mt-1.5 grid grid-cols-2 gap-1.5 sm:grid-cols-5">
          {LOW_TO_HIGH.map((grade) => {
            const dice = hasModifier ? diceTargetForGrade(grade, modifier) : null
            const impossible = dice === '–'
            return (
              <li
                key={grade.id}
                className={`border px-2 py-1 font-mono text-xs ${
                  impossible ? 'border-line/60 bg-night/40 text-muted opacity-55' : grade.badge
                }`}
              >
                <span className="block font-bold">
                  {grade.range} {grade.short}
                </span>
                {dice !== null && (
                  <span className="block text-[11px] text-ink/90">
                    {impossible ? 'Ej möjlig' : `2T6: ${dice}`}
                  </span>
                )}
              </li>
            )
          })}
        </ul>
        {showGuide && (
          <details className="mt-2 border-t border-line/70 pt-2">
            <summary className="cursor-pointer font-mono text-xs text-accent">
              Hur påverkar de fem nivåerna berättelsen, fakta och indikatorer?
            </summary>
            <div className="mt-2">{table}</div>
          </details>
        )}
      </div>
    )
  }

  return table
}

export default GradeScale
