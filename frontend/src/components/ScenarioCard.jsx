const MIN_ACTORS = 2

// Ett scenario i listan på startsidan. Utan tillräckligt många aktörer går det inte att spela.
function ScenarioCard({ scenario }) {
  const { id, title, question, current_turn: turn, actors } = scenario
  const ready = actors.length >= MIN_ACTORS

  return (
    <li
      className={`space-y-3 border border-line p-5 ${ready ? 'bg-panel' : 'border-dashed'}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3 font-mono text-sm uppercase">
        <p className="flex items-center gap-2 text-muted">
          <span
            className={`size-3 rounded-full ${
              ready ? 'bg-accent shadow-[0_0_10px] shadow-accent' : 'border-2 border-muted'
            }`}
          />
          {ready ? 'Pågår' : 'Väntar på aktörer'}
        </p>
        <p className={ready ? 'text-accent' : 'text-muted'}>Drag {turn}</p>
      </div>
      <h3 className="font-mono text-2xl font-bold wrap-anywhere">{title}</h3>
      {question && <p className="wrap-anywhere text-muted">{question}</p>}
      {actors.length > 0 && (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
          {actors.map(({ name, color }, index) => (
            <li key={index} className="flex min-w-0 items-center gap-2 wrap-anywhere">
              <span className="size-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
              {name}
            </li>
          ))}
        </ul>
      )}
      <div className="flex flex-wrap gap-x-6 gap-y-2 border-t border-line pt-3 font-semibold">
        <a href={`#/scenarios/${id}`} className="text-accent hover:text-white">
          {ready ? 'Fortsätt spela' : 'Lägg till aktörer'} <span aria-hidden="true">→</span>
        </a>
        {ready && (
          <a href={`#/scenarios/${id}/report`} className="text-muted hover:text-white">
            Efterhandsanalys
          </a>
        )}
      </div>
    </li>
  )
}

export default ScenarioCard
