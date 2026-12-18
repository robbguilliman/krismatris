// Rubriken på en hopfälld del av handlingskortet. Utan onToggle är den bara en rubrik.
function FoldHeading({ open, onToggle, children }) {
  if (!onToggle) return <h4 className="font-mono text-sm text-accent">{children}</h4>

  return (
    <h4>
      <button
        type="button"
        aria-expanded={open}
        onClick={onToggle}
        className="flex w-full items-center justify-between border border-line px-3 py-1.5 text-left font-mono text-sm text-accent hover:border-accent"
      >
        {children}
        <span aria-hidden="true">{open ? '▴' : '▾'}</span>
      </button>
    </h4>
  )
}

export default FoldHeading
