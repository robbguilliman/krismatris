import { useEffect, useState } from 'react'
import { saveGmCode } from './accessCode.js'
import { setCodeQuestion, setReasonQuestion } from './api.js'
import AiSettingsButton from './components/AiSettingsButton.jsx'
import Crosshair from './components/Crosshair.jsx'
import GmCodeDialog from './components/GmCodeDialog.jsx'
import OverrideDialog from './components/OverrideDialog.jsx'
import SoundToggle from './components/SoundToggle.jsx'
import FirstGame from './pages/FirstGame.jsx' // agy
import NewScenario from './pages/NewScenario.jsx'
import Player from './pages/Player.jsx'
import Presentation from './pages/Presentation.jsx'
import Projector from './pages/Projector.jsx'
import Report from './pages/Report.jsx'
import ScenarioList from './pages/ScenarioList.jsx'
import ScenarioView from './pages/ScenarioView.jsx'

// Adressens #-del avgör vilken sida som visas, så att F5 och bakåtknappen fungerar:
//   #/             scenariolistan
//   #/nytt/2       förberedelserna för ett nytt scenario, steg 2
//   #/scenarios/1  spelvyn för scenario 1
//   #/scenarios/1/report  efterhandsanalysen för scenario 1
//   #/scenarios/1/presentation/data  analysen som bilder i helskärm. Sist står källorna: data, players och ai, med komma mellan
//   #/scenarios/1/projektor  det gemensamma läget, för den delade skärmen
//   #/start/<kod>  öppnas av startprogrammet. Spelledarkoden sparas och adressen blir #/
//   #/spela/<kod>  spelarlänken. Koden sparas och adressen blir #/spela
function App() {
  const [hash, setHash] = useState(window.location.hash)
  const [question, setQuestion] = useState(null) // { answer } när dialogen visas
  const [override, setOverride] = useState(null) // { message, answer } när en regel säger nej

  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  // api.js väntar på svaret när servern har nekat ett anrop.
  useEffect(() => {
    setCodeQuestion(() => new Promise((resolve) => setQuestion({ answer: resolve })))
    setReasonQuestion(
      (message) => new Promise((resolve) => setOverride({ message, answer: resolve })),
    )
    return () => {
      setCodeQuestion(null)
      setReasonQuestion(null)
    }
  }, [])

  const startCode = hash.match(/^#\/start\/(.+)$/)?.[1]
  useEffect(() => {
    if (!startCode) return
    saveGmCode(decodeURIComponent(startCode))
    window.location.replace('#/') // koden ska inte stå kvar i adressfältet
  }, [startCode])

  function handleCode(code) {
    if (code) saveGmCode(code)
    question.answer(code)
    setQuestion(null)
  }

  function handleReason(reason) {
    override.answer(reason)
    setOverride(null)
  }

  const [, scenarioId, subpage, include] =
    hash.match(/^#\/scenarios\/(\d+)(\/report|\/projektor|\/presentation\/([a-z,]+))?$/) ?? []

  if (startCode) return null

  // Projektorvyn har inget sidhuvud, och bara ljudets knappar.
  if (subpage === '/projektor') return <Projector key={scenarioId} scenarioId={scenarioId} />

  // Spelarvyn har inget sidhuvud, för det leder till spelledarens sidor.
  const playerLink = hash.match(/^#\/spela(?:\/([\w-]+))?$/)
  if (playerLink) {
    return (
      <div className="p-4 text-ink sm:p-6">
        <Player code={playerLink[1]} />
      </div>
    )
  }

  const setup = hash.match(/^#\/nytt(?:\/([1-5]))?$/)
  const firstGame = hash === '#/forsta-spelet' // agy

  // Spelledarvyn fyller hela skärmen på en dator och har ett eget sidhuvud. Ljudet ligger under
  // Inställningar.
  const inGame = scenarioId && !subpage

  let page = <ScenarioList />
  if (firstGame) page = <FirstGame /> // agy
  else if (setup) page = <NewScenario wantedStep={Number(setup[1] ?? 1)} />
  else if (include)
    page = <Presentation key={scenarioId} scenarioId={scenarioId} include={include} />
  else if (subpage) page = <Report key={scenarioId} scenarioId={scenarioId} />
  else if (scenarioId) page = <ScenarioView key={scenarioId} scenarioId={scenarioId} />

  return (
    <div className={`p-6 text-ink ${inGame ? 'max-sm:p-3 lg:p-0' : ''}`}>
      <header
        className={`no-print mb-6 flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-line pb-4 ${
          inGame ? 'lg:hidden' : ''
        }`}
      >
        <a href="#/" className="inline-flex items-center gap-3 font-mono text-lg font-bold tracking-widest uppercase max-sm:text-sm max-sm:tracking-normal">
          <Crosshair />
          Krigsspelsledaren
        </a>
        {!inGame && (
          <div className="flex flex-wrap items-center gap-3">
            {!setup && !scenarioId && <AiSettingsButton />}
            <SoundToggle />
          </div>
        )}
      </header>
      {page}
      {question && <GmCodeDialog onDone={handleCode} />}
      {override && <OverrideDialog message={override.message} onDone={handleReason} />}
    </div>
  )
}

export default App
