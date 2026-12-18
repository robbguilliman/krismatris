import { useEffect, useRef } from 'react'
import Button from './Button.jsx'

// En knapp som öppnar en ruta ovanpå sidan, så att inget annat flyttas. Escape eller ett klick
// utanför stänger. Rutan placeras under närmaste förälder med klassen relative,
// längs dess vänsterkant eller högerkant (align).
function Popover({ label, align = 'left', open, onOpenChange, children }) {
  const rootRef = useRef(null)

  useEffect(() => {
    if (!open) return
    const handlePointer = (event) => {
      if (!rootRef.current.contains(event.target)) onOpenChange(false)
    }
    const handleKey = (event) => {
      if (event.key !== 'Escape') return
      onOpenChange(false)
      rootRef.current.querySelector('button').focus()
    }
    document.addEventListener('pointerdown', handlePointer)
    document.addEventListener('keydown', handleKey)
    return () => {
      document.removeEventListener('pointerdown', handlePointer)
      document.removeEventListener('keydown', handleKey)
    }
  }, [open, onOpenChange])

  return (
    <div ref={rootRef}>
      <Button secondary type="button" aria-expanded={open} onClick={() => onOpenChange(!open)}>
        <span className="flex items-center gap-2">{label}</span>
      </Button>
      {open && (
        <div
          className={`absolute top-full z-30 mt-2 w-[min(26rem,100%)] border border-accent bg-panel p-3 shadow-xl shadow-black ${
            align === 'right' ? 'right-0' : 'left-0'
          }`}
        >
          {children}
        </div>
      )}
    </div>
  )
}

export default Popover
