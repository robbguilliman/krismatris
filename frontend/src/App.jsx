import { useEffect, useState } from 'react'
import Report from './pages/Report.jsx'
import ScenarioList from './pages/ScenarioList.jsx'
import ScenarioView from './pages/ScenarioView.jsx'

// Adressens #-del avgör vilken sida som visas, så att F5 och bakåtknappen fungerar:
//   #/             scenariolistan
//   #/scenarios/1  spelvyn för scenario 1
//   #/scenarios/1/report  efterhandsanalysen för scenario 1
function App() {
  const [hash, setHash] = useState(window.location.hash)

  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const [, scenarioId, isReport] = hash.match(/^#\/scenarios\/(\d+)(\/report)?$/) ?? []

  let page = <ScenarioList />
  if (isReport) page = <Report key={scenarioId} scenarioId={scenarioId} />
  else if (scenarioId) page = <ScenarioView key={scenarioId} scenarioId={scenarioId} />

  return (
    <div className="min-h-screen bg-neutral-950 p-6 text-neutral-100">
      <header className="mb-6 border-b border-neutral-700 pb-4">
        <a href="#/" className="font-mono text-lg font-bold tracking-wide">
          Krigsspelsledaren
        </a>
      </header>
      {page}
    </div>
  )
}

export default App
