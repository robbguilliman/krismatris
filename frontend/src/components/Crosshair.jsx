// Appens märke: ett sikte.
function Crosshair() {
  return (
    <svg
      viewBox="0 0 24 24"
      className="size-7 text-accent"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="8" />
      <path d="M12 1v7M12 16v7M1 12h7M16 12h7" />
      <circle cx="12" cy="12" r="1" fill="currentColor" />
    </svg>
  )
}

export default Crosshair
