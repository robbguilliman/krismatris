import Button from './Button.jsx'
import SoundControls from './SoundControls.jsx'
import { useSoundReady } from './sounds.js'
import { GM_VIEW, useSoundOn, useSoundPlace } from './soundSettings.js'

// Ljudet i projektorns hörn. Webbläsaren kräver ett klick på sidan före första ljudet, även efter
// en omladdning. sounds.js lyssnar på alla klick, så knappen behöver ingen egen funktion.
function ProjectorSound() {
  const ready = useSoundReady()
  const on = useSoundOn()
  const place = useSoundPlace()

  // Dämpat tills någon pekar på det, så att det inte stör läget bakom.
  let look = 'opacity-40 hover:opacity-100 has-focus-visible:opacity-100'
  let content = <SoundControls />
  if (place === GM_VIEW) content = <p className="text-sm text-muted">Ljudet spelas i spelledarvyn</p>
  else if (on && !ready) {
    look = ''
    content = <Button type="button">Klicka för ljud</Button>
  }

  return (
    <div className={`fixed right-4 bottom-4 z-20 border border-line bg-panel p-2 ${look}`}>{content}</div>
  )
}

export default ProjectorSound
