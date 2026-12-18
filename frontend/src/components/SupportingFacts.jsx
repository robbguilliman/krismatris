// showHint visar hur spelledaren använder dem, innan handlingen är avgjord.
// Fakta som handlingens argument bygger på. Ett faktum som har upphävts efteråt står kvar.
function SupportingFacts({ facts, showHint }) {
  if (facts.length === 0) return null

  return (
    <div>
      <h4 className="mb-1 font-mono text-sm text-accent">Stöds av fakta</h4>
      <ul className="space-y-1">
        {facts.map((fact) => (
          <li
            key={fact.id}
            className={`border-2 px-2 py-1 leading-tight wrap-anywhere ${
              fact.revoked_turn === null ? 'border-accent' : 'border-dashed border-muted'
            }`}
          >
            {fact.text}
            {fact.revoked_turn !== null && (
              <span className="text-sm text-muted"> (upphävt i drag {fact.revoked_turn})</span>
            )}
          </li>
        ))}
      </ul>
      {showHint && (
        <p className="mt-1 text-sm text-muted">
          Bygger argumentet verkligen på detta? Då talar det för att räkna det som starkt, +1.
        </p>
      )}
    </div>
  )
}

export default SupportingFacts
