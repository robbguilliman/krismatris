import { formatModifier } from './cardEffect.js'
import { BoltIcon, ShieldIcon } from './icons.jsx'

// Ett förmågekort som bricka, med aktörens färg som kant (--actor). Med onClick blir den en
// knapp. spent = förbrukat, pressed = valt, disabled = ger
// ingen effekt just nu, showValue = visa effekten, showUses = visa hur många gånger kortet
// kan användas, note = en kort märkning. Övriga egenskaper, till exempel
// aria-expanded, hamnar på knappen.
function CapabilityChip({
  card,
  spent,
  pressed,
  showValue,
  showUses,
  note,
  disabled,
  onClick,
  ...rest
}) {
  const Tag = onClick ? 'button' : 'span'
  const CardIcon = card.kind === 'privileged' ? ShieldIcon : BoltIcon

  let look = 'border-(--actor) bg-night'
  if (pressed) look = 'border-accent bg-accent font-bold text-night'
  else if (disabled) look = 'border-dashed border-muted bg-night opacity-50'
  else if (spent) look = 'border-line bg-night text-muted'

  return (
    <Tag
      type={onClick ? 'button' : undefined}
      onClick={onClick}
      disabled={onClick ? disabled : undefined}
      aria-pressed={pressed}
      className={`inline-flex min-h-9 items-center max-md:min-h-11 gap-2 border-2 px-2 py-1 text-left leading-tight wrap-anywhere ${look} ${
        onClick ? 'enabled:hover:border-accent disabled:cursor-not-allowed' : ''
      }`}
      {...rest}
    >
      <CardIcon />
      <span className={spent ? 'line-through' : ''}>{card.name}</span>
      {showValue && <span className="font-mono font-bold">{formatModifier(card.value)}</span>}
      {showUses && (
        <span className="text-sm">
          {card.uses_left === null ? 'obegränsat' : `${card.uses_left} kvar`}
        </span>
      )}
      {note && <span className="border border-current px-1 text-sm">{note}</span>}
      {spent && <span className="sr-only">(förbrukat)</span>}
    </Tag>
  )
}

export default CapabilityChip
