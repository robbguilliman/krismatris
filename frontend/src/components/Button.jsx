// secondary ger en diskret knapp för mindre viktiga val.
function Button({ secondary = false, ...props }) {
  const look = secondary
    ? 'border border-neutral-700 px-3 py-1 text-sm text-neutral-300 hover:border-neutral-400'
    : 'bg-neutral-100 px-4 py-2 text-neutral-950'

  return <button className={`rounded font-mono disabled:opacity-50 ${look}`} {...props} />
}

export default Button
