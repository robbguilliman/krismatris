// En rad om var i draget gruppen är, i stället för stegraden. text är line från phaseOf.
function TurnLine({ text }) {
  return (
    <p className="panel px-4 py-3 font-mono text-xl font-bold text-accent" aria-live="polite">
      {text}
    </p>
  )
}

export default TurnLine
