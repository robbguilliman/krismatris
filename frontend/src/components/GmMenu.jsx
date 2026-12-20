import { useState } from 'react'
import Button from './Button.jsx'
import ExportScenario from './ExportScenario.jsx'
import Popover from './Popover.jsx'
import ResetScenario from './ResetScenario.jsx'
import SoundToggle from './SoundToggle.jsx'
import SwitchMode from './SwitchMode.jsx'
import { canSwitchToFull, modeName } from '../features.js'

// Det som spelledaren sällan ändrar under ett drag. onTool(id) öppnar en ruta, se ToolDialog.
// loadPackage hämtar filen till exporten.
function GmMenu({ scenario, onTool, onSwitchMode, loadPackage, onReset }) {
  const [open, setOpen] = useState(false)

  function openTool(id) {
    setOpen(false)
    onTool(id)
  }

  async function handleReset() {
    await onReset()
    setOpen(false)
  }

  return (
    <Popover label="Inställningar" align="right" open={open} onOpenChange={setOpen}>
      <div className="flex flex-col items-start gap-3">
        <p>
          <a
            href={`#/scenarios/${scenario.id}/report`}
            className="font-mono text-accent underline underline-offset-4"
          >
            Visa efterhandsanalys (AAR)
          </a>
        </p>
        <Button secondary type="button" onClick={() => openTool('bjudin')}>
          Bjud in spelare
        </Button>
        <Button secondary type="button" onClick={() => openTool('ai')}>
          AI och kostnad
        </Button>
        <p className="text-sm text-muted">Ni spelar i {modeName(scenario.mode).toLowerCase()}.</p>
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
