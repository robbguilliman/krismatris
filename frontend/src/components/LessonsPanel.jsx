// "Drag 2: ", "Drag 1 och 3: " eller inget, när lärdomen inte hör till något drag.
function turnLabel(turns) {
  if (turns.length === 0) return ''
  if (turns.length === 1) return `Drag ${turns[0]}: `
  return `Drag ${turns.slice(0, -1).join(', ')} och ${turns.at(-1)}: `
}

// Ett stycke i förslaget, med en knapp som lägger till det i slutsatserna.
function Suggestion({ text, conclusions, onAdd }) {
  const added = conclusions.includes(text)
  return (
    <li className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 py-3">
      <p className="min-w-0 flex-1 basis-72 wrap-anywhere">{text}</p>
      {added ? (
        <span className="text-sm text-muted">Finns i slutsatserna</span>
      ) : (
        <button
          type="button"
          className="text-sm text-accent underline underline-offset-4"
          onClick={() => onAdd(text)}
        >
          Lägg till
        </button>
      )}
    </li>
  )
}

// Ett äldre AI-förslag på lärdomar, från före AI-analysen. Det går att läsa och lägga till i
// slutsatserna, men inte att skapa nya. conclusions är texten i fältet just nu, onAdd lägger till ett
// stycke i det.
function LessonsPanel({ lessons, conclusions, onAdd }) {
  const parts = [
    ['Svar på analysfrågan', [lessons.answer]],
    ['Vändpunkter', lessons.turning_points.map(({ turn, text }) => `Drag ${turn}: ${text}`)],
    ['Lärdomar', lessons.lessons.map(({ turns, text }) => turnLabel(turns) + text)],
    ['Det här visar spelet inte', lessons.limits],
  ]

  return (
    <details className="mb-6 max-w-3xl border border-dashed border-accent/60 p-4">
      <summary className="cursor-pointer font-mono font-bold text-accent">
        Äldre lärdomar, förslag från AI
      </summary>
      <div className="mt-4 space-y-4">
        <p className="text-sm text-muted">
          Skrivet av {lessons.model}. AI:n kan ha fel. Det ni lägger till går att ändra i fältet
          nedanför.
        </p>
        {parts
          .filter(([, texts]) => texts.length > 0)
          .map(([title, texts]) => (
            <section key={title}>
              <h4 className="font-mono text-sm font-bold">{title}</h4>
              <ul className="divide-y divide-line">
                {texts.map((text) => (
                  <Suggestion key={text} text={text} conclusions={conclusions} onAdd={onAdd} />
                ))}
              </ul>
            </section>
          ))}
      </div>
    </details>
  )
}

export default LessonsPanel
