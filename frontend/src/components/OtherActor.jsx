import CounterForm from './CounterForm.jsx'
import PlayerCounters from './PlayerCounters.jsx'
import ProjectorAction from './ProjectorAction.jsx'

// En annan aktör i spelarvyn. Handlingen visas när spelledaren avslöjar den.
// news är det som hände medan sidan var öppen, se usePolledScenario.
function OtherActor({
  actor,
  actors = [],
  actions,
  turnActions = [],
  facts,
  revealed,
  news,
  ownActorId,
  onAddCounter,
  onDeleteCounter,
}) {
  return (
    <section className="actor-surface space-y-3 p-4" style={{ '--actor': actor.color }}>
      <h3 className="font-mono text-lg font-bold">{actor.name}</h3>
      {actor.gm_controlled && <p className="text-sm text-accent">Styrs av spelledaren</p>}
      {actions.length === 0 && <p className="text-muted">Har inte lagt sin handling än.</p>}
      {actions.map((action) => {
        const open = revealed && action.success === null
        return (
          <div key={action.id} className="space-y-3">
            <ProjectorAction
              action={action}
              actors={actors}
              turnActions={turnActions}
              revealed={revealed || action.success !== null}
              facts={facts}
              animate={news.includes(`action-${action.id}`)}
            />
            <PlayerCounters
              counters={action.player_counters}
              ownActorId={ownActorId}
              onDelete={open && onDeleteCounter ? onDeleteCounter : undefined}
            />
            {onAddCounter && (
              <CounterForm open={open} onSave={(text) => onAddCounter(action.id, text)} />
            )}
          </div>
        )
      })}
    </section>
  )
}

export default OtherActor
