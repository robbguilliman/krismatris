import { useEffect, useState } from 'react'
import {
  deleteScenario,
  deleteTemplate,
  getScenarios,
  getTemplates,
  startTemplate,
} from '../api.js'
import AiSettings from '../components/AiSettings.jsx'
import Briefing from '../components/Briefing.jsx'
import Button from '../components/Button.jsx'
import ImportScenario from '../components/ImportScenario.jsx'
import ScenarioCard from '../components/ScenarioCard.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import TemplateCard from '../components/TemplateCard.jsx'
import TurnSteps from '../components/TurnSteps.jsx'
import { MODES } from '../features.js'

const GUIDE_URL = 'https://github.com/robbguilliman/krismatris/blob/main/SPELGUIDE.md'

// Startsidan: vad spelet är, omgångarna som pågår, hur ett drag går till och mallarna.
function ScenarioList() {
  const [scenarios, setScenarios] = useState(null) // null = inte hämtat än
  const [templates, setTemplates] = useState(null)
  const [error, setError] = useState(null)
  const [aiOpen, setAiOpen] = useState(false) // hämtas först vid klick, för det kräver spelledarkoden
  const [importCount, setImportCount] = useState(0) // antal klick på Importera, 0 = stängd

  useEffect(() => {
    Promise.all([getScenarios(), getTemplates()])
      .then(([newScenarios, newTemplates]) => {
        setScenarios(newScenarios)
        setTemplates(newTemplates)
      })
      .catch((err) => setError(err.message))
  }, [])

  async function handleStart(key, choices) {
    const run = await startTemplate(key, choices)
    window.location.hash = `#/scenarios/${run.id}`
  }

  async function handleDeleteRun(id) {
    await deleteScenario(id)
    setScenarios(await getScenarios())
  }

  async function handleDelete(key) {
    await deleteTemplate(key)
    setTemplates(await getTemplates())
  }

  const finished = scenarios?.filter((scenario) => scenario.status === 'finished') ?? []
  const active = scenarios?.filter((scenario) => scenario.status !== 'finished') ?? []

  return (
    <main className="mx-auto max-w-7xl space-y-10">
      <Briefing
        intro={templates?.find((template) => template.intro)}
        loading={templates === null && !error}
        scenarios={active}
        importOpen={importCount > 0}
        onStart={handleStart}
        onImport={() => setImportCount(importCount + 1)}
      />
      {importCount > 0 && (
        <ImportScenario
          focusCount={importCount}
          onSaved={async () => setTemplates(await getTemplates())}
          onStart={handleStart}
          onClose={() => setImportCount(0)}
        />
      )}
      {error && <p className="text-red-400">{error}</p>}

      {active.length > 0 && (
        <section>
          <SectionTitle>Pågående omgångar</SectionTitle>
          <p className="mb-4 text-muted">
            En omgång är ett helt spel, från första till sista draget. Omgång 2 är alltså det andra
            spelet på samma mall, inte drag 2.
          </p>
          <ul className="space-y-4">
            {active.map((scenario) => (
              <ScenarioCard key={scenario.id} scenario={scenario} onDelete={handleDeleteRun} />
            ))}
          </ul>
        </section>
      )}

      <TurnSteps />

      <section>
        <SectionTitle>Mallar</SectionTitle>
        <p className="mb-4 text-muted">
          En mall är ett färdigt scenario som aldrig ändras när ni spelar. Varje start skapar ett nytt
          spel från drag 1, en omgång.
        </p>
        <dl className="mb-4 grid gap-x-8 gap-y-2 text-sm md:grid-cols-2">
          {MODES.map(({ id, name, text }) => (
            <div key={id}>
              <dt className="font-mono font-bold text-accent">{name}</dt>
              <dd>{text}</dd>
            </div>
          ))}
        </dl>
        <p className="mb-4 text-sm text-muted">
          Reglerna är desamma. Ni kan byta från grundläge till fullt läge mitt i spelet.
        </p>
        {templates === null && !error && <p className="text-muted">Hämtar mallar</p>}
        <ul className="grid items-start gap-4 lg:grid-cols-2">
          {templates?.map((template) => (
            <TemplateCard
              key={template.key}
              template={template}
              runCount={
                scenarios.filter((scenario) => scenario.template_key === template.key).length
              }
              onStart={handleStart}
              onDelete={handleDelete}
            />
          ))}
        </ul>
      </section>

      {finished.length > 0 && (
        <section>
          <SectionTitle>Avslutade omgångar</SectionTitle>
          <ul className="space-y-4">
            {finished.map((scenario) => (
              <ScenarioCard key={scenario.id} scenario={scenario} onDelete={handleDeleteRun} />
            ))}
          </ul>
        </section>
      )}

      <section className="space-y-4">
        <Button secondary type="button" aria-expanded={aiOpen} onClick={() => setAiOpen(!aiOpen)}>
          {aiOpen ? 'Stäng AI-inställningar' : 'AI-inställningar'}
        </Button>
        {aiOpen && (
          <div className="panel p-5">
            <AiSettings />
          </div>
        )}
      </section>

      <footer className="flex flex-wrap justify-between gap-x-6 gap-y-2 border-t border-line pt-4 text-sm text-muted">
        <p>Började som en endags-hackathon · React, FastAPI och SQLite</p>
        <a
          href={GUIDE_URL}
          target="_blank"
          rel="noreferrer"
          className="text-accent underline underline-offset-4"
        >
          Spelguide på GitHub
        </a>
      </footer>
    </main>
  )
}

export default ScenarioList
