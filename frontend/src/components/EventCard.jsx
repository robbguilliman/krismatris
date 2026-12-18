// Ett uppvänt händelsekort. animate vänder kortet, när det drogs alldeles nyss.
function EventCard({ card, animate = false }) {
  return (
    <article
      className={`w-full max-w-sm border-4 border-double border-night bg-ink p-4 text-night shadow-[0_0_18px] shadow-accent/40 ${
        animate ? 'motion-safe:animate-flip' : ''
      }`}
    >
      <p className="font-mono text-sm font-bold tracking-widest uppercase">Händelse</p>
      <h3 className="mt-1 font-mono text-xl font-bold">{card.title}</h3>
      <p className="mt-2 leading-snug">{card.text}</p>
    </article>
  )
}

export default EventCard
