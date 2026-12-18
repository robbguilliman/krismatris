// Rubrik med markering till vänster och en linje som fyller resten av raden.
function SectionTitle({ as: Heading = 'h2', children }) {
  return (
    <Heading className="mb-4 flex items-center gap-3 font-mono text-xl font-bold tracking-widest uppercase">
      <span className="h-5 w-1.5 bg-accent" />
      {children}
      <span className="h-px flex-1 bg-line" />
    </Heading>
  )
}

export default SectionTitle
