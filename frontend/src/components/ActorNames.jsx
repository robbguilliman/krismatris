// Aktörernas namn med sin färg, på en rad. actors är { name, color }.
function ActorNames({ actors }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
      {actors.map(({ name, color }, index) => (
        <li key={index} className="flex min-w-0 items-center gap-2 wrap-anywhere">
          <span className="size-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
          {name}
        </li>
      ))}
    </ul>
  )
}

export default ActorNames
