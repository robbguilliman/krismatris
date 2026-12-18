function ActorColumn({ actor }) {
  return (
    <section
      className="rounded border border-l-4 border-neutral-800 bg-neutral-900 p-4"
      style={{ borderLeftColor: actor.color }}
    >
      <h3 className="font-mono text-lg">{actor.name}</h3>
      <p className="mt-1 text-sm text-neutral-400">{actor.goal || 'Inget mål angivet'}</p>
    </section>
  )
}

export default ActorColumn
