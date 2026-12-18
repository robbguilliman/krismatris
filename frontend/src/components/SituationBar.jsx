// Lägesfältet överst: drag (eller annan etikett), titel, analysfråga och bakgrund.
function SituationBar({ label, scenario, children }) {
  return (
    <section className="rounded border border-neutral-700 bg-neutral-900">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-b border-neutral-700 px-6 py-4">
        <p className="bg-neutral-100 px-3 py-1 font-mono text-2xl font-bold text-neutral-950">
          {label}
        </p>
        <h1 className="font-mono text-2xl font-bold">{scenario.title}</h1>
        <div className="ml-auto">{children}</div>
      </div>
      {(scenario.question || scenario.background) && (
        <div className="space-y-3 px-6 py-4">
          {scenario.question && <p className="max-w-5xl text-xl">{scenario.question}</p>}
          {scenario.background && (
            <p className="max-w-5xl whitespace-pre-line text-neutral-300">{scenario.background}</p>
          )}
        </div>
      )}
    </section>
  )
}

export default SituationBar
