// Lägesfältet överst: drag (eller annan etikett), titel, analysfråga och bakgrund.
// situation är valfri: indikatorer och gällande fakta, under bakgrunden.
// footer är en valfri rad längst ned, till exempel kortleken.
function SituationBar({ label, scenario, situation, footer, children }) {
  return (
    <section className="panel grid md:grid-cols-[auto_1fr]">
      <div className="flex items-center justify-center border-b border-line bg-accent/10 px-8 py-4 md:border-r md:border-b-0">
        <p className="font-mono text-4xl font-bold tracking-wider text-accent">{label}</p>
      </div>
      <div className="space-y-4 px-6 py-5">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
          <h1 className="font-mono text-2xl font-bold">{scenario.title}</h1>
          {children}
        </div>
        {scenario.question && (
          <div className="border-l-2 border-accent pl-4">
            <h2 className="font-mono text-sm tracking-widest text-accent uppercase">Analysfråga</h2>
            <p className="max-w-5xl text-xl">{scenario.question}</p>
          </div>
        )}
        {scenario.background && (
          <p className="max-w-5xl whitespace-pre-line text-muted">{scenario.background}</p>
        )}
        {situation}
      </div>
      {footer && <div className="border-t border-line px-6 py-5 md:col-span-2">{footer}</div>}
    </section>
  )
}

export default SituationBar
