// secondary ger en diskret knapp för mindre viktiga val.
function Button({ secondary = false, ...props }) {
  const look = secondary
    ? 'border border-neutral-600 px-3 py-1 text-sm text-neutral-200 hover:border-neutral-300'
    : 'bg-neutral-100 px-4 py-2 font-bold text-neutral-950 enabled:hover:bg-white'

  return <button className={`rounded font-mono disabled:opacity-50 ${look}`} {...props} />
}

export default Button
