import { useEffect, useState } from 'react'
import { getScenarios } from '../api.js'
import Briefing from '../components/Briefing.jsx'
import ImportScenario from '../components/ImportScenario.jsx'
import ScenarioCard from '../components/ScenarioCard.jsx'
import ScenarioForm from '../components/ScenarioForm.jsx'
import SectionTitle from '../components/SectionTitle.jsx'
import TurnSteps from '../components/TurnSteps.jsx'

const GUIDE_URL = 'https://github.com/robbguilliman/krismatris/blob/main/SPELGUIDE.md'

// Startsidan: vad spelet är, hur ett drag går till och vilka scenarier som finns.
function ScenarioList() {
  const [scenarios, setScenarios] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)
  const [formOpen, setFormOpen] = useState(false)
  const [focusCount, setFocusCount] = useState(0)
  const [importCount, setImportCount] = useState(0) // antal klick på Importera, 0 = stängd

  useEffect(() => {
    getScenarios()
      .then(setScenarios)
      .catch((err) => setError(err.message))
  }, [])

  function handleNewScenario() {
    setFormOpen(true)
    setFocusCount(focusCount + 1)
  }

  return (
    <main className="mx-auto max-w-7xl space-y-10">
      <Briefing
        scenarios={scenarios}
        formOpen={formOpen}
        importOpen={importCount > 0}
        onNewScenario={handleNewScenario}
        onImport={() => setImportCount(importCount + 1)}
      />
      {importCount > 0 && (
        <ImportScenario focusCount={importCount} onClose={() => setImportCount(0)} />
      )}
      <TurnSteps />

      <div className={`grid items-start gap-8 ${formOpen ? 'lg:grid-cols-[3fr_2fr]' : ''}`}>
        <section className="min-w-0">
          <SectionTitle>Pågående scenarier</SectionTitle>
          {error && <p className="text-red-400">{error}</p>}
          {scenarios === null && !error && <p className="text-muted">Hämtar scenarier</p>}
          {scenarios?.length === 0 && (
            <p className="text-muted">Inga scenarier än. Skapa det första.</p>
          )}
          <ul className="space-y-4">
            {scenarios?.map((scenario) => (
              <ScenarioCard key={scenario.id} scenario={scenario} />
            ))}
          </ul>
        </section>
        {formOpen && <ScenarioForm focusCount={focusCount} onCancel={() => setFormOpen(false)} />}
      </div>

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
