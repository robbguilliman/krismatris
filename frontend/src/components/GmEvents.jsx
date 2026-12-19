// Spelledarhändelser: något som spelledaren berättar och som inte hör till en handling.
function GmEvents({ events }) {
  if (events.length === 0) return null

  return (
    <ul className="space-y-3" aria-label="Spelledarhändelser">
      {events.map((event) => (
        <li key={event.id} className="border-l-4 border-accent bg-panel px-4 py-3 wrap-anywhere">
          <p className="font-mono text-sm text-accent">Spelledarhändelse</p>
          <p className="text-lg leading-snug">{event.text}</p>
        </li>
      ))}
    </ul>
  )
}

export default GmEvents
