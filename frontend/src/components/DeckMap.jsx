import { useState } from 'react'
import MapAnnotations from './MapAnnotations.jsx'
import MapBackdrop from './MapBackdrop.jsx'
import Token from './Token.jsx'

// agy: Slutkartan i bildleken (Presentera i helskärm och Spara som PDF).
// Återanvänder exakt samma kartbakgrund, taktiska ritningar och markörer som spelet.
function DeckMap({ block }) {
  const [imageRatio, setImageRatio] = useState(1.25)
  const ratio = block.map_image_id ? imageRatio : 1.25
  const width = Math.min(1160, Math.round(528 * ratio))

  return (
    <div className="flex h-[534px] w-full items-center justify-center">
      <div
        style={{ width: `${width}px` }}
        className="@container relative overflow-hidden border border-line bg-panel"
      >
        <MapBackdrop
          mapTemplate={block.map_template}
          mapImageId={block.map_image_id}
          mapOverlay={block.map_overlay}
          zones={block.zones}
          onImageRatio={setImageRatio}
        />
        <MapAnnotations annotations={block.annotations} aspectRatio={ratio} />
        {block.tokens.map((token) => (
          <Token
            key={token.id}
            token={token}
            actor={block.actors.find((actor) => actor.id === token.actor_id)}
            locked
          />
        ))}
      </div>
    </div>
  )
}

export default DeckMap
