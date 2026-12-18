import { useEffect, useState } from 'react'
import ScenarioList from './pages/ScenarioList.jsx'
import ScenarioView from './pages/ScenarioView.jsx'

// Adressens #-del avgör vilken sida som visas, så att F5 och bakåtknappen fungerar:
//   #/             scenariolistan
//   #/scenarios/1  spelvyn för scenario 1
function App() {
  const [hash, setHash] = useState(window.location.hash)

  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const scenarioId = hash.match(/^#\/scenarios\/(\d+)$/)?.[1]

  return (
    <div className="min-h-screen bg-neutral-950 p-6 text-neutral-100">
      <header className="mb-6 border-b border-neutral-800 pb-4">
        <a href="#/" className="font-mono text-xl tracking-wide">
          Krigsspelsledaren
        </a>
      </header>
      {scenarioId ? <ScenarioView key={scenarioId} scenarioId={scenarioId} /> : <ScenarioList />}
    </div>
  )
}

export default App
