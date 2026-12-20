import BriefingRadar from './BriefingRadar.jsx'
import PlayIntro from './PlayIntro.jsx'
import { PlusIcon, UploadIcon } from './icons.jsx'

const BUTTON = 'inline-flex min-h-13 items-center gap-3 px-5 py-2 font-mono font-bold'

// Startsidans inledning. intro är mallen för den som är ny, scenarios de pågående omgångarna.
function Briefing({
  intro,
  loading,
  scenarios,
  importOpen,
  onStart,
  onImport,
}) {
  const openRun = scenarios.filter((run) => run.template_key === intro?.key).at(-1)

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
          {loading && <span className={`${BUTTON} invisible w-96`} />}
          {intro && (
            <PlayIntro template={intro} openRun={openRun} onStart={onStart} className={BUTTON} />
          )}
          <a
            href="#/nytt"
            className={`${BUTTON} border border-accent text-accent hover:bg-accent/10`}
          >
            <PlusIcon />
            Nytt scenario
          </a>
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
          <strong className="text-ink">Nytt scenario</strong> bygger ni själva i fem steg, och
          spelet startar när allt är klart. <strong className="text-ink">Importera</strong> bygger en komplett
          mall av er text, och visar en checklista över vad som behövs.
        </p>
        <p className="text-sm text-muted">
          Människor bedömer. Appen räknar, slår tärningar och loggar.{' '}
          {/* agy */}
          <a href="#/forsta-spelet" className="text-accent underline underline-offset-4 hover:text-ink">
            Ditt första spel
          </a>
        </p>
      </div>
      <div className="flex justify-center max-lg:hidden lg:w-72">
        <BriefingRadar />
      </div>
    </section>
  )
}

export default Briefing
