// Scenariots bakgrund, hopfälld tills någon vill läsa den.
function Background({ text }) {
  return (
    <details>
      <summary className="cursor-pointer font-mono text-sm text-accent">Bakgrund</summary>
      <p className="mt-2 max-w-5xl whitespace-pre-line text-muted">{text}</p>
    </details>
  )
}

export default Background
