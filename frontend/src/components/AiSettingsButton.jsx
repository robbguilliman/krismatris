import { useState } from 'react'
import AiSettings from './AiSettings.jsx'
import Button from './Button.jsx'
import SectionTitle from './SectionTitle.jsx'
import ToolDialog from './ToolDialog.jsx'

// Knappen i startsidans sidhuvud. Inställningen hämtas först när rutan öppnas, för den kräver
// spelledarkoden.
function AiSettingsButton() {
  const [open, setOpen] = useState(false)

  return (
    <>
      <Button secondary type="button" onClick={() => setOpen(true)}>
        AI-inställningar
      </Button>
      <ToolDialog label="AI-inställningar" open={open} onClose={() => setOpen(false)}>
        <SectionTitle>AI-inställningar</SectionTitle>
        {open && <AiSettings />}
      </ToolDialog>
    </>
  )
}

export default AiSettingsButton
