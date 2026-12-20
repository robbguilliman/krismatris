import { planDetails } from './setupSuggestions.js'

function PlanList({ title, items, empty }) {
  return (
    <div className="min-w-0 space-y-1 border border-line p-3 text-sm">
      <h4 className="font-mono font-bold text-accent">{title}</h4>
      {items.length === 0 && <p className="text-muted">{empty}</p>}
      <ul className="space-y-1">
        {items.map((item) => (
          <li key={item} className="wrap-anywhere">
            {item}
          </li>
        ))}
      </ul>
    </div>
  )
}

// Visas före klicket i steg 4: vad AI:n kommer att skapa, och vad som redan finns och behålls.
function DetailsPlan({ draft }) {
  const { kept, created, missing } = planDetails(draft)
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-2">
        <PlanList title="Finns redan och ändras inte" items={kept} empty="Inget än" />
        <PlanList title="Skapas av AI:n" items={created} empty="Allt är ifyllt" />
      </div>
      {missing.length > 0 && (
        <p className="border border-line p-3 text-sm">
          Är tomt och skapas inte här: {missing.join(', ')}. Gå tillbaka till steget och skriv, eller
          använd knappen där.
        </p>
      )}
    </div>
  )
}

export default DetailsPlan
