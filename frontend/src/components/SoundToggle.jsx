import Button from './Button.jsx'
import { playDrop } from './sounds.js'
import { setSoundOn, useSoundOn } from './soundSettings.js'

// Valet sparas i webbläsaren, så att det gäller även nästa gång.
function SoundToggle() {
  const on = useSoundOn()

  function handleClick() {
    setSoundOn(!on)
    playDrop() // hörs bara när ljudet just slogs på
  }

  return (
    <Button secondary type="button" onClick={handleClick}>
      Ljud {on ? 'på' : 'av'}
    </Button>
  )
}

export default SoundToggle
