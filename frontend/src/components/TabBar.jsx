import { useState } from 'react'

// Flikarna längst ned på en smal skärm. tabs är { id, label, content }.
// content är en text som ändras när något nytt har hänt på fliken. Då får den en prick, tills
// någon öppnar den.
function TabBar({ tabs, active, onChange }) {
  const [seen, setSeen] = useState(() =>
    Object.fromEntries(tabs.map(({ id, content }) => [id, content])),
  )
  const shown = tabs.find(({ id }) => id === active)
  if (seen[active] !== shown.content) setSeen({ ...seen, [active]: shown.content })

  function handleClick(id) {
    onChange(id)
    window.scrollTo(0, 0)
  }

  return (
    <nav
      aria-label="Delar av spelet"
      className="fixed inset-x-0 bottom-0 z-40 flex border-t border-accent bg-panel pb-[env(safe-area-inset-bottom)] lg:hidden"
    >
      {tabs.map(({ id, label, content }) => {
        const isNew = id !== active && seen[id] !== content
        return (
          <button
            key={id}
            type="button"
            aria-current={id === active ? 'page' : undefined}
            onClick={() => handleClick(id)}
            className={`relative min-h-14 min-w-0 flex-1 border-t-4 px-1 font-mono ${
              id === active ? 'border-accent font-bold text-accent' : 'border-transparent'
            }`}
          >
            {label}
            {isNew && (
              <span className="absolute top-2 ml-1 size-2.5 rounded-full bg-accent">
                <span className="sr-only"> (nytt)</span>
              </span>
            )}
          </button>
        )
      })}
    </nav>
  )
}

export default TabBar
