import Button from './Button.jsx'

// En lista med rader som går att lägga till, ändra och ta bort. children(rad, onChange) ger fälten.
// name är vad en rad heter, till exempel Händelsekort.
function DetailRows({ name, addLabel, items, max, newItem, onChange, children }) {
  return (
    <div className="space-y-3">
      {items.length > 0 && (
        <ol className="space-y-3">
          {items.map((item, index) => (
            <li key={index} className="min-w-0 space-y-3 border border-line p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="font-mono text-sm text-accent">
                  {name} {index + 1}
                </h4>
                <Button
                  secondary
                  type="button"
                  aria-label={`Ta bort ${name.toLowerCase()} ${index + 1}`}
                  onClick={() => onChange(items.filter((_, i) => i !== index))}
                >
                  Ta bort
                </Button>
              </div>
              {children(item, (changed) =>
                onChange(items.map((old, i) => (i === index ? changed : old))),
              )}
            </li>
          ))}
        </ol>
      )}
      {items.length < max ? (
        <Button secondary type="button" onClick={() => onChange([...items, newItem()])}>
          {addLabel}
        </Button>
      ) : (
        <p className="text-sm text-muted">Högst {max} får plats.</p>
      )}
    </div>
  )
}

export default DetailRows
