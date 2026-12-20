import { SETUP_STEPS } from './setupDraft.js'

// Var i förberedelserna man är. Steg till och med openStep går att öppna.
function SetupSteps({ step, openStep }) {
  return (
    <nav aria-label="Förberedelser">
      <ol className="grid grid-cols-2 gap-2 font-mono lg:grid-cols-5">
        {SETUP_STEPS.map((name, index) => {
          const number = index + 1
          const current = number === step
          const look = `flex h-full min-h-12 items-center gap-2 border-t-4 px-3 py-2 ${
            current ? 'border-accent bg-accent/10 font-bold text-accent' : 'border-line text-muted'
          }`
          const text = (
            <>
              <span>{number < step ? '✓' : number}</span>
              <span className="min-w-0">{name}</span>
            </>
          )
          return (
            <li key={name}>
              {number <= openStep ? (
                <a
                  href={`#/nytt/${number}`}
                  aria-current={current ? 'step' : undefined}
                  className={`${look} hover:text-white`}
                >
                  {text}
                </a>
              ) : (
                <span className={look}>{text}</span>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}

export default SetupSteps
