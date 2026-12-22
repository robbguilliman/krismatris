import { useState } from 'react'
import BackupRun from './BackupRun.jsx'
import Button from './Button.jsx'
import ExportScenario from './ExportScenario.jsx'
import Popover from './Popover.jsx'
import ResetScenario from './ResetScenario.jsx'
import SoundControls from './SoundControls.jsx'
import SwitchMode from './SwitchMode.jsx'
import { GM_VIEW, PROJECTOR, setSoundPlace, useSoundPlace } from './soundSettings.js'
import { canSwitchToFull, modeName } from '../features.js'

// Det som spelledaren sällan ändrar under ett drag. onTool(id) öppnar en ruta, se ToolDialog.
// loadPackage hämtar filen till exporten. onPrintSheet skriver ut spelarbladet (agy).
function GmMenu({ scenario, onTool, onSwitchMode, loadPackage, onPrintSheet, onReset }) {
  const [open, setOpen] = useState(false)
  const soundHere = useSoundPlace() === GM_VIEW

  function openTool(id) {
    setOpen(false)
    onTool(id)
  }

  async function handleReset() {
    await onReset()
    setOpen(false)
  }

  // agy
  async function handlePrintSheet() {
    setOpen(false)
    await onPrintSheet()
  }

  return (
    <Popover label="Inställningar" align="right" open={open} onOpenChange={setOpen}>
      <div className="flex flex-col items-start gap-3">
        <Button secondary type="button" onClick={() => openTool('ai')}>
          AI och kostnad
        </Button>
        {/* agy: ladda upp eller byt egen kartbild direkt i en pågående omgång */}
        <Button secondary type="button" onClick={() => openTool('egen-karta')}>
          Egen kartbild
        </Button>
        <p className="text-sm text-muted">Ni spelar i {modeName(scenario.mode).toLowerCase()}.</p>
        {canSwitchToFull(scenario) && <SwitchMode onSwitch={onSwitchMode} />}
        <SoundControls />
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            checked={soundHere}
            onChange={(event) => setSoundPlace(event.target.checked ? GM_VIEW : PROJECTOR)}
            className="mt-1 size-4 accent-accent"
          />
          <span>
            Spela ljud här
            <span className="block text-sm text-muted">Annars spelas ljuden från projektorn.</span>
          </span>
        </label>
        {/* agy */}
        {onPrintSheet && (
          <Button secondary type="button" onClick={handlePrintSheet}>
            Skriv ut spelarblad
          </Button>
        )}
        <ExportScenario load={loadPackage} />
        <BackupRun scenarioId={scenario.id} />
        <ResetScenario
          backToBasic={scenario.mode !== scenario.start_mode}
          onReset={handleReset}
        />
      </div>
    </Popover>
  )
}

export default GmMenu
