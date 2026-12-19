import BriefingRadar from './BriefingRadar.jsx'
import { PlayIcon, PlusIcon, UploadIcon } from './icons.jsx'

const EXAMPLE_TITLE = 'Stormen över Västerö'
const BUTTON = 'inline-flex min-h-13 items-center gap-3 px-5 py-2 font-mono font-bold'

// Startsidans inledning. scenarios är null tills listan är hämtad.
function Briefing({ scenarios, formOpen, importOpen, onNewScenario, onImport }) {
  const example = scenarios?.find((scenario) => scenario.title === EXAMPLE_TITLE)

  return (
    <section className="panel grid items-center gap-10 p-6 sm:p-10 lg:grid-cols-[1fr_auto]">
      <div className="min-w-0 space-y-5">
        <p className="font-mono text-sm tracking-widest text-accent uppercase">
          Matrisspel för scenarioanalys
        </p>
        <h1 className="font-mono text-3xl leading-tight font-bold sm:text-5xl">
          En debatt med tärning.
        </h1>
        <p className="max-w-2xl text-xl text-muted">
          Parterna argumenterar för sina drag, tärningen avgör och appen sammanställer
          efterhandsanalysen åt er.
        </p>
        <div className="flex flex-wrap gap-4">
          {/* Osynlig medan listan hämtas, så att sidan inte hoppar. Borta om exemplet saknas. */}
          {(example || scenarios === null) && (
            <a
              href={example && `#/scenarios/${example.id}`}
              className={`${BUTTON} bg-accent text-night hover:bg-white ${example ? '' : 'invisible'}`}
            >
              <PlayIcon />
              Spela exemplet: {EXAMPLE_TITLE}
            </a>
          )}
          <button
            type="button"
            aria-expanded={formOpen}
            onClick={onNewScenario}
            className={`${BUTTON} border border-accent text-accent hover:bg-accent/10`}
          >
            <PlusIcon />
            Nytt scenario
          </button>
          <button
            type="button"
            aria-expanded={importOpen}
            onClick={onImport}
            className={`${BUTTON} border border-accent text-accent hover:bg-accent/10`}
          >
            <UploadIcon />
            Importera scenario
          </button>
        </div>
        <p className="max-w-2xl text-sm text-muted">
          <strong className="text-ink">Nytt scenario</strong> är ett tomt spel utan karta och
          händelsekort. <strong className="text-ink">Importera</strong> bygger ett komplett
          scenario av er text, och visar en checklista över vad som behövs.
        </p>
        <p className="text-sm text-muted">
          Människor bedömer. Appen räknar, slår tärningar och loggar.
        </p>
      </div>
      <div className="flex justify-center lg:w-72">
        <BriefingRadar />
      </div>
    </section>
  )
}

export default Briefing
