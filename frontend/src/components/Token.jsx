import { HiddenIcon } from './icons.jsx'

const NEUTRAL_COLOR = '#e8f2f7'

// En markör. x och y är procent av kartans storlek och pekar på symbolens mitt.
// near är true när markören ligger inom radarns räckvidd. Då lyses namnet upp.
// small ger mindre text på en bred skärm, där spelledarens karta är liten.
// own är true för spelarens egna markörer i spelarvyn.
// En obekräftad markör har streckad ram. Servern skickar den bara till dem som får se den.
// locked är true när markören inte får flyttas. Då går den bara att klicka på.
// clickThrough släpper igenom klick till kartan, så att en annan markör kan ställas här.
function Token({
  token,
  small = false,
  actor,
  selected,
  near,
  own,
  dragging,
  locked,
  clickThrough,
  onSelect,
  dragHandlers,
}) {
  const color = actor?.color ?? NEUTRAL_COLOR
  const labelOnLeft = token.x > 65 // så att namnet inte hamnar utanför kartan

  const Tag = onSelect ? 'button' : 'div' // utan onSelect går markören bara att se
  const controls = onSelect && {
    type: 'button',
    'aria-pressed': selected,
    ...dragHandlers,
    onClick: (event) => {
      event.stopPropagation() // annars räknas det också som ett klick på kartan
      onSelect()
    },
  }

  return (
    <Tag
      {...controls}
      className={`absolute flex items-center gap-2 font-mono text-sm font-bold whitespace-nowrap select-none ${small ? 'lg:gap-0 lg:text-xs' : ''} ${
        dragging ? 'z-10 cursor-grabbing' : 'transition-[left,top] duration-500'
      } ${onSelect && !locked ? 'touch-none' : ''} ${
        !dragging && onSelect ? (locked ? 'cursor-pointer' : 'cursor-grab') : ''
      } ${
        labelOnLeft ? 'flex-row-reverse' : ''
      } ${selected ? 'z-10' : ''} ${clickThrough ? 'pointer-events-none' : ''}`}
      style={{
        left: `${token.x}%`,
        top: `${token.y}%`,
        transform: labelOnLeft ? 'translate(calc(-100% + 12px), -50%)' : 'translate(-12px, -50%)',
      }}
    >
      <span className="flex size-6 items-center justify-center">
        <span
          className={`size-4.5 rotate-45 border-2 border-white ${selected ? 'motion-safe:animate-pulse' : ''}`}
          style={{
            backgroundColor: actor ? color : 'var(--color-night)',
            boxShadow: `0 0 ${selected ? '18px 6px' : '8px 1px'} ${color}`,
          }}
        />
      </span>
      <span
        className={`flex items-center gap-1 px-1.5 ${token.confirmed ? 'border' : 'border-2 border-dashed'} ${near ? 'bg-accent text-night' : 'bg-night/85 text-ink'} ${selected || own ? 'outline-2 outline-white' : ''}`}
        style={{ borderColor: color }}
      >
        {!token.confirmed && <HiddenIcon />}
        {token.label}
        {!token.confirmed && <span className="sr-only"> (dold)</span>}
      </span>
    </Tag>
  )
}

export default Token
