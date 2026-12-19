// Visar hur långt en aktör har kommit i draget.
function StatusLamp({ actions }) {
  let label = 'Redo'
  let lamp = 'bg-accent shadow-[0_0_10px] shadow-accent'
  if (actions.length === 0) {
    label = 'Väntar'
    lamp = 'border-2 border-muted'
  } else if (actions.every((action) => action.success !== null)) {
    label = 'Avgjord'
    lamp = 'bg-ink'
  }

  return (
    <span className="flex items-center gap-2 font-mono text-sm text-muted">
      <span className={`size-3 rounded-full ${lamp}`} />
      {label}
    </span>
  )
}

export default StatusLamp
