import { useFeature } from '../features.js'
import { formatModifier } from './cardEffect.js'
import { describeModifier, SUCCESS_THRESHOLD } from './modifier.js'

// Siffran som läggs till slaget, med alla delar inräknade. Visas för alla före slaget.
// announced kommer från servern: { argument, card, capabilities, gm, total }.
function AnnouncedNumber({ announced }) {
  const graded = useFeature('graded_outcome')
  const { argument, card, capabilities, gm, coordination = 0, total } = announced
  const cards = [{ name: 'Förmågekort', value: capabilities }]

  return (
    <div className="border-2 border-accent bg-accent/10 p-3" aria-live="polite">
      <p className="font-mono text-sm text-accent">Läggs till slaget</p>
      <p className="flex flex-wrap items-baseline gap-x-4">
        <strong className="font-mono text-5xl">{formatModifier(total)}</strong>
        <strong className="text-lg">
          Ni behöver {SUCCESS_THRESHOLD - total} eller mer på tärningarna
        </strong>
      </p>
      <p className="mt-1 font-mono text-sm text-muted">
        {describeModifier(argument, card, cards, gm, coordination)}
      </p>
      {graded && (
        <p className="mt-1 text-xs text-muted">
          Efter slaget visar appen vilken av de fem nivåerna slutsumman landade på.
        </p>
      )}
    </div>
  )
}

export default AnnouncedNumber
