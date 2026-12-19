// secondary ger en diskret knapp för mindre viktiga val.
// blocked är en nedtonad knapp som en regel säger nej till. Den går att klicka på, och då frågar
// OverrideDialog om spelledaren vill göra det ändå.
function Button({ secondary = false, blocked = false, ...props }) {
  let look = 'border border-line px-3 py-1 text-sm text-accent hover:border-accent'
  if (!secondary) {
    look = blocked
      ? 'border border-dashed border-muted bg-line px-5 py-2 font-bold tracking-wide text-muted hover:border-accent hover:text-ink'
      : 'bg-accent px-5 py-2 font-bold tracking-wide text-night enabled:hover:bg-white disabled:bg-line disabled:text-muted'
  }

  return (
    <button
      className={`font-mono disabled:cursor-not-allowed ${look}`}
      title={blocked ? 'En regel säger nej. Klicka för att se varför.' : undefined}
      {...props}
    />
  )
}

export default Button
