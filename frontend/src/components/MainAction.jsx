import { useContext } from 'react'
import { createPortal } from 'react-dom'
import Button from './Button.jsx'
import MainLine from './MainLine.jsx'
import { MainSlot } from './mainSlot.js'

// Spara-knappen till ett formulär. I spelledarvyn visas den längst ned, alltid på samma plats, med
// status och hint bredvid. Annars står den i formuläret. form är formulärets id: knappen ligger
// utanför formuläret på sidan, men skickar det ändå.
function MainAction({ form, status, hint, disabled, children }) {
  const slot = useContext(MainSlot)
  if (!slot) return <Button disabled={disabled}>{children}</Button>

  return createPortal(
    <MainLine status={status} hint={hint} skip={slot.skip}>
      <Button form={form} disabled={disabled}>
        {children}
      </Button>
    </MainLine>,
    slot.element,
  )
}

export default MainAction
