import SectionTitle from './SectionTitle.jsx'
import { formatModifier } from './cardEffect.js'

// Korten, indikatorerna, fakta och AI-underlaget före start eller import. content är ett paket, se
// ScenarioPackage i backend. after är det som ska stå sist.
function MaterialReview({ content, after }) {
  return (
    <section className="space-y-3">
      <SectionTitle as="h3">Kort, indikatorer och fakta</SectionTitle>
      <Part title="Händelsekort" items={content.event_cards}>
        {(card) => (
          <>
            <strong>{card.title}</strong> {card.text}{' '}
            {card.modifier !== 0 && (
              <span className="font-mono text-accent">
                {card.actor ?? 'Alla aktörer'} {formatModifier(card.modifier)}
              </span>
            )}
          </>
        )}
      </Part>
      <Part title="Indikatorer" items={content.indicators}>
        {(indicator) => (
          <>
            <strong>{indicator.name}</strong> börjar på {indicator.start_value} av 10. Högt
            värde är {indicator.higher_is_better ? 'bra' : 'dåligt'}.
          </>
        )}
      </Part>
      <Part title="Startfakta" items={content.start_facts}>
        {(fact) => fact}
      </Part>
      <Part
        title="AI-underlag och AI-kriterier"
        items={[content.ai_background, content.ai_criteria].filter(Boolean)}
      >
        {(text) => <span className="whitespace-pre-line">{text}</span>}
      </Part>
      {after}
    </section>
  )
}

// En rad med antalet, som går att öppna. Är det tomt syns det direkt.
function Part({ title, items, children }) {
  if (items.length === 0) return <p className="text-muted">{title}: inga</p>
  return (
    <details className="border border-line px-4 py-2">
      <summary className="cursor-pointer font-mono font-bold">
        {title}: {items.length}
      </summary>
      <ul className="mt-2 space-y-1 text-sm">
        {items.map((item, index) => (
          <li key={index} className="wrap-anywhere">
            {children(item)}
          </li>
        ))}
      </ul>
    </details>
  )
}

export default MaterialReview
