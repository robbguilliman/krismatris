import { useState } from 'react'
import ExportScenario from './ExportScenario.jsx'
import Popover from './Popover.jsx'
import ResetScenario from './ResetScenario.jsx'
import SoundToggle from './SoundToggle.jsx'
import SwitchMode from './SwitchMode.jsx'
import { canSwitchToFull } from '../features.js'

// Det som spelledaren sällan behöver under ett drag. loadPackage hämtar filen till exporten.
function GmMenu({ scenario, onSwitchMode, loadPackage, onReset }) {
  const [open, setOpen] = useState(false)

  async function handleReset() {
    await onReset()
    setOpen(false)
  }

  return (
    <Popover label="Meny ▾" align="right" open={open} onOpenChange={setOpen}>
      <div className="flex flex-col items-start gap-3">
        <p>
          <a
            href={`#/scenarios/${scenario.id}/report`}
            className="font-mono text-accent underline underline-offset-4"
          >
            Visa efterhandsanalys (AAR)
          </a>
        </p>
        {canSwitchToFull(scenario) && <SwitchMode onSwitch={onSwitchMode} />}
        <SoundToggle />
        <ExportScenario load={loadPackage} />
        <ResetScenario
          backToBasic={scenario.mode !== scenario.start_mode}
          onReset={handleReset}
        />
      </div>
    </Popover>
  )
}

export default GmMenu
