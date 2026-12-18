import { formatModifier } from './cardEffect.js'

// Ett uppvänt händelsekort. animate vänder kortet, när det drogs alldeles nyss.
function EventCard({ card, actors, animate = false }) {
  const target = actors.find((actor) => actor.id === card.actor_id)?.name ?? 'Alla aktörer'

  return (
    <article
      className={`w-full max-w-sm border-4 border-double border-night bg-ink p-4 text-night shadow-[0_0_18px] shadow-accent/40 ${
        animate ? 'motion-safe:animate-flip' : ''
      }`}
    >
      <p className="font-mono text-sm font-bold tracking-widest uppercase">Händelse</p>
      <h3 className="mt-1 font-mono text-xl font-bold">{card.title}</h3>
      <p className="mt-2 leading-snug">{card.text}</p>
      {card.modifier !== 0 && (
        <p className="mt-3 inline-block bg-night px-2 py-1 font-mono font-bold text-ink">
          {target} {formatModifier(card.modifier)}
        </p>
      )}
    </article>
  )
}

export default EventCard
