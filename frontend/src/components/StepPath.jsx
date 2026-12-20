import { STEP_NAMES } from './turnPhase.js'

// Var i draget gruppen är. Klara steg går att klicka på, för att titta tillbaka.
// step är steget som gäller, view är steget som visas. Utan onView går stegen bara att läsa, som på
// projektorn och i spelarvyn. Där är de större (large).
function StepPath({ step, view = step, onView, large = false }) {
  return (
    <>
      <p className="font-mono font-bold md:hidden">
        Steg {step} av {STEP_NAMES.length}: {STEP_NAMES[step - 1]}
      </p>
      <ol
        aria-label="Steg i draget"
        className={`flex items-center font-mono max-md:hidden ${large ? 'lg:text-lg' : 'text-sm'}`}
      >
        {STEP_NAMES.map((name, index) => {
          const number = index + 1
          const done = number < step
          const current = number === step
          let circle = 'border-line'
          if (done) circle = 'border-accent text-accent'
          if (current) circle = 'border-accent bg-accent text-night'
          const look = `flex items-center gap-2 whitespace-nowrap ${
            current ? 'font-bold text-ink' : 'text-muted'
          }`
          const content = (
            <>
              <span
                className={`flex size-7 shrink-0 items-center justify-center rounded-full border-2 font-bold ${circle}`}
              >
                {done ? '✓' : number}
              </span>
              {name}
            </>
          )
          return (
            <li key={name} className="flex items-center" aria-current={current ? 'step' : undefined}>
              {index > 0 && (
                <span
                  aria-hidden="true"
                  className={`h-0.5 ${large ? 'mx-2 w-2 xl:w-7' : 'mx-1 w-2 min-[90rem]:mx-2 min-[90rem]:w-7'} ${number <= step ? 'bg-accent' : 'bg-line'}`}
                />
              )}
              {onView && (done || (current && view !== step)) ? (
                <button
                  type="button"
                  aria-pressed={view === number}
                  title={current ? 'Tillbaka till steget ni är på' : 'Titta tillbaka'}
                  onClick={() => onView(number)}
                  className={`${look} max-lg:min-h-11 underline-offset-4 hover:text-ink hover:underline ${
                    view === number ? 'text-ink underline' : ''
                  }`}
                >
                  {content}
                  {done && <span className="sr-only"> (klart)</span>}
                </button>
              ) : (
                <span className={look}>
                  {content}
                  {done && <span className="sr-only"> (klart)</span>}
                </span>
              )}
            </li>
          )
        })}
      </ol>
    </>
  )
}

export default StepPath
