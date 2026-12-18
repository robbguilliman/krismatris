// Gällande fakta för den som bara läser, det nyaste först. facts får innehålla upphävda.
function FactList({ facts, turn }) {
  const valid = facts
    .filter((fact) => fact.revoked_turn === null)
    .sort((a, b) => b.created_turn - a.created_turn || a.id - b.id)

  if (valid.length === 0) return <p className="text-muted">Inga fakta än.</p>

  return (
    <ul className="space-y-1 text-lg">
      {valid.map((fact) => (
        <li key={fact.id} className="border-l-2 border-accent pl-3 wrap-anywhere">
          {fact.created_turn === turn && (
            <strong className="mr-2 bg-accent px-1.5 font-mono text-sm text-night">NY</strong>
          )}
          {fact.text}
        </li>
      ))}
    </ul>
  )
}

export default FactList
