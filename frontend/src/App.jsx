import { useEffect, useState } from 'react'
import Crosshair from './components/Crosshair.jsx'
import SoundToggle from './components/SoundToggle.jsx'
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
    <div className="p-6 text-ink">
      <header className="mb-6 flex items-center justify-between gap-4 border-b border-line pb-4">
        <a href="#/" className="inline-flex items-center gap-3 font-mono text-lg font-bold tracking-widest uppercase">
          <Crosshair />
          Krigsspelsledaren
        </a>
        <SoundToggle />
      </header>
      {page}
    </div>
  )
}

export default App
