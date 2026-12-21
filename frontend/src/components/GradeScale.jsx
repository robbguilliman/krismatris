import { OUTCOME_GRADES } from './modifier.js'

// Samma fem nivåer från sämst till bäst för den vågräta skalan efter ett slag.
const LOW_TO_HIGH = [...OUTCOME_GRADES].reverse()

// agy: Visar de fem utfallsnivåerna i fullt läge.
// Skalan ändrar aldrig tärningsslaget eller modifieraren – den används efter slaget för att visa
// vad som tillförs i sammanfattningen av utfallet.
// - activeId: visas direkt efter slaget i Outcome, med den aktuella nivån tydligt upplyst.
// - collapsible: diskret utfällbar tabell i AdjudicateForm om spelledaren vill tjuvkika före slaget.
// - standard: full förklaring och tabell inne i Så spelar ni.
function GradeScale({ activeId = null, collapsible = false, forPlayer = false }) {
  if (activeId) {
    return (
      <div className="w-full space-y-1.5">
        <p className="font-mono text-xs text-muted">
          Var slaget landade (påverkar inte slaget, bara sammanfattningen av utfallet):
        </p>
        <ol
          aria-label="Utfallsskala i fullt läge"
          className="grid grid-cols-2 gap-1 sm:grid-cols-5"
        >
          {LOW_TO_HIGH.map((grade) => {
            const active = grade.id === activeId
            return (
              <li
                key={grade.id}
                aria-current={active ? 'step' : undefined}
                className={`min-w-0 border px-1.5 py-1 font-mono text-[11px] leading-tight ${
                  active ? grade.activeBadge : 'border-line/50 bg-night/40 text-muted opacity-45'
                }`}
              >
                <span className="block font-bold">{grade.range}</span>
                <span className="block break-words">{grade.short}</span>
              </li>
            )
          })}
        </ol>
      </div>
    )
  }

  const table = (
    <div className="space-y-2 text-xs">
      <p className="text-muted">
        {forPlayer
          ? 'Tabellen ändrar aldrig hur slaget räknas ut före kastet och ger inga egna plus eller minus. Den används först efter slaget: slutsumman (2T6 + modifierare) visar vad som tillförs i sammanfattningen av utfallet.'
          : 'Tabellen ändrar aldrig hur du räknar argument före slaget och ger inga egna plus eller minus. Den används först efter slaget: slutsumman (2T6 + modifierare) visar vad du tillför i sammanfattningen av utfallet. Avgör du utan tärning visas bara Lyckad eller Misslyckad.'}
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-line font-mono text-muted">
              <th className="py-1 pr-3">Slutsumma</th>
              <th className="py-1 pr-3">Utfall</th>
              <th className="py-1">Vad som tillförs i sammanfattningen</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line/60">
            {OUTCOME_GRADES.map((grade) => (
              <tr key={grade.id}>
                <td className="py-1.5 pr-3 font-mono whitespace-nowrap text-ink">{grade.range}</td>
                <td className="py-1.5 pr-3 font-mono font-bold whitespace-nowrap">{grade.label}</td>
                <td className="py-1.5 text-muted">
                  {forPlayer ? grade.impact : grade.gmAction}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )

  if (collapsible) {
    return (
      <details className="text-sm">
        <summary className="cursor-pointer font-mono text-xs text-accent">
          Visa de fem nivåerna för utfallssammanfattningen (används efter slaget)
        </summary>
        <div className="mt-2 border border-line bg-night/60 p-3">{table}</div>
      </details>
    )
  }

  return table
}

export default GradeScale
