import { useEffect, useState } from 'react'
import {
  deleteScenario,
  deleteTemplate,
  getScenarios,
  getTemplates,
  startTemplate,
} from '../api.js'
import Briefing from '../components/Briefing.jsx'
import ImportScenario from '../components/ImportScenario.jsx'
import ScenarioCard from '../components/ScenarioCard.jsx'
import ScenarioForm from '../components/ScenarioForm.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import TemplateCard from '../components/TemplateCard.jsx'
import TurnSteps from '../components/TurnSteps.jsx'

const GUIDE_URL = 'https://github.com/robbguilliman/krismatris/blob/main/SPELGUIDE.md'

// Startsidan: vad spelet är, hur ett drag går till, mallarna och omgångarna.
function ScenarioList() {
  const [scenarios, setScenarios] = useState(null) // null = inte hämtat än
  const [templates, setTemplates] = useState(null)
  const [error, setError] = useState(null)
  const [formOpen, setFormOpen] = useState(false)
  const [focusCount, setFocusCount] = useState(0)
  const [importCount, setImportCount] = useState(0) // antal klick på Importera, 0 = stängd

  useEffect(() => {
    Promise.all([getScenarios(), getTemplates()])
      .then(([newScenarios, newTemplates]) => {
        setScenarios(newScenarios)
        setTemplates(newTemplates)
      })
      .catch((err) => setError(err.message))
  }, [])

  function handleNewScenario() {
    setFormOpen(true)
    setFocusCount(focusCount + 1)
  }

  async function handleStart(key, withMap) {
    const run = await startTemplate(key, withMap)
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
        formOpen={formOpen}
        importOpen={importCount > 0}
        onStart={handleStart}
        onNewScenario={handleNewScenario}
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
      <TurnSteps />

      {error && <p className="text-red-400">{error}</p>}

      <section>
        <SectionTitle>Mallar</SectionTitle>
        <p className="mb-4 text-muted">
          En mall är ett färdigt scenario som aldrig ändras när ni spelar. Varje start skapar ett nytt
          spel från drag 1, en omgång.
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

      <div className={`grid items-start gap-8 ${formOpen ? 'lg:grid-cols-[2fr_3fr]' : ''}`}>
        <section className="min-w-0">
          <SectionTitle>Pågående omgångar</SectionTitle>
          <p className="mb-4 text-muted">
            En omgång är ett helt spel, från första till sista draget. Omgång 2 är alltså det andra
            spelet på samma mall, inte drag 2. Vill ni spela vidare väljer ni Fortsätt spela.
          </p>
          {scenarios === null && !error && <p className="text-muted">Hämtar omgångar</p>}
          {scenarios && active.length === 0 && (
            <p className="text-muted">Ingen omgång pågår. Starta en från en mall.</p>
          )}
          <ul className="space-y-4">
            {active.map((scenario) => (
              <ScenarioCard key={scenario.id} scenario={scenario} onDelete={handleDeleteRun} />
            ))}
          </ul>
        </section>
        {formOpen && <ScenarioForm focusCount={focusCount} onCancel={() => setFormOpen(false)} />}
      </div>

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

      <footer className="flex flex-wrap justify-between gap-x-6 gap-y-2 border-t border-line pt-4 text-sm text-muted">
        <p>Byggd under en endags-hackathon · React, FastAPI och SQLite</p>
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
