// Förflyttningar i text, till exempel "Reparationslag 1: Kraftstationen → Norra byarna".
// moves har fått markörens namn med moveLabels.
function MoveList({ title, moves }) {
  if (moves.length === 0) return null
  return (
    <div>
      <h4 className="font-mono text-sm text-accent">{title}</h4>
      <ul>
        {moves.map((move) => (
          <li key={move.id}>
            {move.label}: {move.from_zone} → {move.to_zone}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default MoveList
