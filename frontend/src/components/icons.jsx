// Appens ikoner, i samma stil som Crosshair: tunna linjer i textens färg.
function Icon({ className = 'size-7 text-accent', strokeWidth = 1.5, children }) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={`shrink-0 ${className}`}
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

export const CardsIcon = () => (
  <Icon>
    <rect x="7" y="3" width="12" height="16" rx="1.5" />
    <path d="M5 6v14a1 1 0 0 0 1 1h10" />
  </Icon>
)

export const FlagIcon = () => (
  <Icon>
    <path d="M5 21V4" />
    <path d="M5 4h11l-2 4 2 4H5" />
  </Icon>
)

export const RevealIcon = () => (
  <Icon>
    <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
    <circle cx="12" cy="12" r="3" />
  </Icon>
)

export const ObjectionIcon = () => (
  <Icon>
    <path d="M4 5h16v11H9l-5 4z" />
    <path d="M12 8v4M12 14.5v.01" />
  </Icon>
)

export const DieIcon = () => (
  <Icon>
    <rect x="3" y="3" width="18" height="18" rx="3" />
    <circle cx="8" cy="8" r="1.2" fill="currentColor" />
    <circle cx="12" cy="12" r="1.2" fill="currentColor" />
    <circle cx="16" cy="16" r="1.2" fill="currentColor" />
  </Icon>
)

export const PinIcon = () => (
  <Icon>
    <path d="M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z" />
    <circle cx="12" cy="10" r="2" />
  </Icon>
)

export const ForwardIcon = () => (
  <Icon>
    <path d="M5 6l6 6-6 6M13 6l6 6-6 6" />
  </Icon>
)

export const PlayIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M7 4l12 8-12 8z" />
  </Icon>
)

export const PlusIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M12 5v14M5 12h14" />
  </Icon>
)

// Förmågekort: blixt för bonus, som förbrukas, och sköld för privilegierat.
export const BoltIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M13 2L5 14h6l-1 8 9-13h-6z" />
  </Icon>
)

export const ShieldIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z" />
  </Icon>
)

// Dold markör: ett överstruket öga.
export const HiddenIcon = () => (
  <Icon className="size-4" strokeWidth={2}>
    <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
    <circle cx="12" cy="12" r="3" />
    <path d="M4 3l16 18" />
  </Icon>
)

// Insikt: glödlampa.
export const BulbIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M9 17c0-2-3-3.5-3-7a6 6 0 0 1 12 0c0 3.5-3 5-3 7z" />
    <path d="M10 21h4" />
  </Icon>
)

export const UploadIcon = () => (
  <Icon className="size-5" strokeWidth={2}>
    <path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4" />
  </Icon>
)
