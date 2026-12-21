import { coordinationInfo } from './coordination.js'

// agy: Visar samordningsstatus på ett handlingskort (spelledarvy, projektor, spelarvy och rapport).
// - Före avslöjandet: diskret påminnelse till den egna aktören/spelledaren.
// - Efter avslöjandet, ömsesidigt: tydlig grön/cyan bricka (+1 om godkänd av spelledaren).
// - Efter avslöjandet, ensidigt: tydlig bärnstensfärgad bricka (ej bekräftat av motparten).
function CoordinationBadge({ action, turnActions = [], actors = [], revealed = true }) {
  const info = coordinationInfo(action, turnActions, actors, revealed)
  if (!info) return null

  const { target, mutual } = info
  const bonus = (action.coordination_modifier ?? 0) > 0

  if (!revealed) {
    return (
      <p className="inline-flex flex-wrap items-center gap-1.5 border border-line bg-night px-2 py-0.5 font-mono text-xs text-muted">
        <span aria-hidden="true">⇄</span>
        <span>
          Samordning vald: {target.name} (ingen avisering skickas – visas när draget avslöjas)
        </span>
      </p>
    )
  }

  if (mutual) {
    return (
      <p className="inline-flex flex-wrap items-center gap-1.5 border border-emerald-400/70 bg-emerald-500/15 px-2 py-0.5 font-mono text-xs font-bold text-emerald-300">
        <span aria-hidden="true">⇄</span>
        <span>Samordnad med {target.name}</span>
        {bonus && <span className="border border-emerald-300/60 px-1 text-[11px]">+1</span>}
      </p>
    )
  }

  return (
    <p className="inline-flex flex-wrap items-center gap-1.5 border border-amber-400/70 bg-amber-500/15 px-2 py-0.5 font-mono text-xs text-amber-200">
      <span aria-hidden="true">→</span>
      <span>Förutsatte stöd från {target.name} (inte bekräftat)</span>
    </p>
  )
}

export default CoordinationBadge
