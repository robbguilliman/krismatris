import SoundToggle from './SoundToggle.jsx'
import { playDrop } from './sounds.js'
import { setVolume, useSoundOn, useVolume } from './soundSettings.js'

// Ljudknappen och volymen. Ett kort ljud hörs när reglaget släpps.
function SoundControls() {
  const on = useSoundOn()
  const volume = useVolume()

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <SoundToggle />
      <label className={`flex items-center gap-3 text-sm text-muted ${on ? '' : 'opacity-50'}`}>
        Volym
        <input
          type="range"
          min="0"
          max="100"
          step="5"
          value={volume}
          disabled={!on}
          onChange={(event) => setVolume(event.target.value)}
          onPointerUp={() => playDrop()}
          onKeyUp={() => playDrop()}
          className="w-32 accent-accent"
        />
      </label>
    </div>
  )
}

export default SoundControls
