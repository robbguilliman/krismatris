import { HiddenIcon } from './icons.jsx'

const NEUTRAL_COLOR = '#7c8fa3'

// En markör. x och y är procent av kartans storlek och pekar på symbolens mitt.
// Storleken följer kartans faktiska bredd (@container i Map/PlacePicker/ScenarioReview) med fasta
// pixlar så att varken liten sidokarta eller projektorns större textstorlek får markörer att
// täcka varandra.
// near är true när markören ligger inom radarns räckvidd. Då lyses namnet upp.
// own är true för spelarens egna markörer i spelarvyn.
// En obekräftad markör har streckad ram. Servern skickar den bara till dem som får se den.
// locked är true när markören inte får flyttas. Då går den bara att klicka på.
// clickThrough släpper igenom klick till kartan, så att en annan markör kan ställas här.
function Token({
  token,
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
      title={token.label}
      className={`group absolute flex items-center gap-1 font-mono text-[10px] leading-tight font-bold whitespace-nowrap select-none [--dot:14px] hover:z-20 focus-visible:z-20 @min-[460px]:gap-1.5 @min-[460px]:text-[11px] @min-[460px]:[--dot:18px] @min-[680px]:text-[13px] @min-[680px]:leading-snug @min-[680px]:[--dot:22px] ${
        dragging ? 'z-20 cursor-grabbing' : 'transition-[left,top] duration-500'
      } ${onSelect && !locked ? 'touch-none' : ''} ${
        !dragging && onSelect ? (locked ? 'cursor-pointer' : 'cursor-grab') : ''
      } ${
        labelOnLeft ? 'flex-row-reverse' : ''
      } ${selected ? 'z-20' : ''} ${clickThrough ? 'pointer-events-none' : ''}`}
      style={{
        left: `${token.x}%`,
        top: `${token.y}%`,
        transform: labelOnLeft
          ? 'translate(calc(-100% + var(--dot) / 2), -50%)'
          : 'translate(calc(var(--dot) / -2), -50%)',
      }}
    >
      <span className="flex h-(--dot) w-(--dot) shrink-0 items-center justify-center">
        <span
          className={`h-[9px] w-[9px] rotate-45 border-[1.5px] @min-[460px]:h-[12px] @min-[460px]:w-[12px] @min-[460px]:border-2 @min-[680px]:h-[15px] @min-[680px]:w-[15px] ${
            actor ? 'border-white' : 'border-[#9fb3c8]'
          } ${selected ? 'motion-safe:animate-pulse' : ''}`}
          style={{
            backgroundColor: actor ? color : 'var(--color-night)',
            boxShadow: `0 0 ${selected ? '14px 4px' : '6px 1px'} ${color}`,
          }}
        />
      </span>
      <span
        className={`token-label flex max-w-[105px] items-center gap-1 px-1 py-0 group-hover:max-w-none group-focus-visible:max-w-none @min-[460px]:max-w-[140px] @min-[460px]:px-1.5 @min-[460px]:py-[1px] @min-[680px]:max-w-none @min-[680px]:py-0.5 ${
          token.confirmed ? 'border' : 'border-2 border-dashed'
        } ${near ? 'bg-accent text-night' : 'bg-night/85 text-ink'} ${
          selected || own ? 'outline-2 outline-offset-1 outline-white' : ''
        }`}
        style={{ borderColor: color }}
      >
        {!token.confirmed && <HiddenIcon />}
        <span className="truncate group-hover:overflow-visible @min-[680px]:overflow-visible">
          {token.label}
        </span>
        {!token.confirmed && <span className="sr-only"> (dold)</span>}
      </span>
    </Tag>
  )
}

export default Token
