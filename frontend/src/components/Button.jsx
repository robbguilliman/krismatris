// secondary ger en diskret knapp för mindre viktiga val.
function Button({ secondary = false, ...props }) {
  const look = secondary
    ? 'border border-line px-3 py-1 text-sm text-accent hover:border-accent'
    : 'bg-accent px-5 py-2 font-bold tracking-wide text-night enabled:hover:bg-white disabled:bg-line disabled:text-muted'

  return <button className={`font-mono disabled:cursor-not-allowed ${look}`} {...props} />
}

export default Button
