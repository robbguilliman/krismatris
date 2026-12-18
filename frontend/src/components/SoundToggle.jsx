import { useState } from 'react'
import Button from './Button.jsx'
import { isSoundOn, playDrop, setSoundOn } from './sounds.js'

// Valet sparas i webbläsaren, så att det gäller även nästa gång.
function SoundToggle() {
  const [on, setOn] = useState(isSoundOn)

  function handleClick() {
    setSoundOn(!on)
    setOn(!on)
    playDrop() // hörs bara när ljudet just slogs på
  }

  return (
    <Button secondary onClick={handleClick}>
      Ljud {on ? 'på' : 'av'}
    </Button>
  )
}

export default SoundToggle
