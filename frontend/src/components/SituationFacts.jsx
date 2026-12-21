import { useState } from 'react'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'
import FactForm from './FactForm.jsx'
import Popover from './Popover.jsx'
import SectionTitle from './SectionTitle.jsx'

const VISIBLE = 6

// Läget: det som är sant just nu, det nyaste först. facts är bara de som gäller.
// revoked är de som har upphävts. De går att lägga till igen med ett klick.
// indicators behövs för att påminna om att mätaren inte ändras när ett faktum upphävs.
// usedIds är fakta som någon handling hänvisar till. De går att upphäva men inte ta bort.
function SituationFacts({
  facts,
  revoked,
  indicators,
  turn,
  usedIds,
  onAdd,
  onRevoke,
  onRestore,
  onDelete,
}) {
  const [showAll, setShowAll] = useState(false)
  const [explaining, setExplaining] = useState(false)
  const [adding, setAdding] = useState(false)
  const newestFirst = [...facts].sort((a, b) => b.created_turn - a.created_turn || a.id - b.id)
  const shown = showAll ? newestFirst : newestFirst.slice(0, VISIBLE)

  // Varje text en gång, och bara om den inte gäller igen.
  const earlierTexts = [...new Set(revoked.map((fact) => fact.text))].filter(
    (text) => !facts.some((fact) => fact.text === text),
  )

  const revokedNow = revoked.filter((fact) => fact.revoked_turn === turn)

  const noteFor = (fact) =>
    indicators.some((indicator) => fact.text.startsWith(`${indicator.name}:`))
      ? 'Mätaren ändras inte av detta. Ångra ändringen vid mätaren om den var fel.'
      : undefined

  async function handleAdd(text) {
    const saved = await onAdd({ text, source_action_id: null })
    if (saved) setAdding(false)
    return saved
  }

  return (
    <section aria-label="Läget">
      <SectionTitle>Läget</SectionTitle>
      <div className="panel p-5">
        {/* agy: relative så att Popover öppnas under knappen, inte längst ned i panelen */}
        <div className="relative flex flex-wrap items-center gap-x-4 gap-y-2">
          <Popover label="Lägg till faktum" open={adding} onOpenChange={setAdding}>
            <div className="space-y-4">
              <FactForm label="Vad är sant nu?" autoFocus onAdd={handleAdd} />
              {earlierTexts.length > 0 && (
                <div>
                  <p className="mb-1 text-sm text-muted">
                    Upphävda fakta. Klicka på ett som gäller igen.
                  </p>
                  <div className="flex max-h-60 flex-wrap gap-2 overflow-y-auto">
                    {earlierTexts.map((text) => (
                      <button
                        key={text}
                        type="button"
                        onClick={() => handleAdd(text)}
                        className="border-2 border-line bg-night px-2 py-1 text-left leading-tight wrap-anywhere hover:border-accent"
                      >
                        + {text}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </Popover>
          <Button
            secondary
            type="button"
            aria-expanded={explaining}
            onClick={() => setExplaining(!explaining)}
          >
            Vad är fakta? {explaining ? '▴' : '▾'}
          </Button>
        </div>
        {explaining && (
          <div className="mt-2 max-w-4xl space-y-2 text-sm text-muted">
            <p>
              Det här är sant i spelet just nu. Ett faktum ger inget plus av sig självt. Så blir det
              +1 på slaget:
            </p>
            <ol className="list-decimal space-y-1 pl-5">
              <li>
                <strong className="text-ink">Spelaren</strong> använder faktumet i Argument för, till
                exempel: Bron är öppen, så lastbilarna kommer fram i dag.
              </li>
              <li>
                <strong className="text-ink">Spelaren</strong> väljer faktumet under Stöds av fakta
                och sparar handlingen.
              </li>
              <li>
                <strong className="text-ink">Spelledaren</strong> bedömer argumentet före slaget. Är
                det starkt höjs Antal starka argument för med 1. Det är här plusset kommer.
              </li>
              <li>
                <strong className="text-ink">Spelledaren</strong> klickar Avgör, och tärningarna slås.
              </li>
            </ol>
            <p>
              Plusset gäller per starkt argument, inte per faktum. Fakta som tillkommer när draget
              har börjat avgöras används från nästa drag.
            </p>
          </div>
        )}
        {facts.length === 0 && <p className="mt-4 text-muted">Inga fakta än.</p>}
        <ul className="mt-4 space-y-1">
          {shown.map((fact) => (
            <li key={fact.id} className="flex flex-wrap items-baseline gap-x-3">
              <span className="min-w-0 text-lg wrap-anywhere">
                {fact.created_turn === turn && (
                  <strong className="mr-1 bg-accent px-1.5 font-mono text-sm text-night">NY</strong>
                )}{' '}
                {fact.text}
              </span>
              <ConfirmButton
                label="Upphäv"
                confirmLabel="Ja, upphäv"
                note={noteFor(fact)}
                onConfirm={() => onRevoke(fact.id, null)}
              />
              {fact.created_turn === turn && !usedIds.includes(fact.id) && (
                <ConfirmButton
                  label="Ta bort"
                  confirmLabel="Ja, ta bort"
                  note={noteFor(fact)}
                  onConfirm={() => onDelete(fact.id)}
                />
              )}
            </li>
          ))}
        </ul>
        {revokedNow.length > 0 && (
          <ul aria-label="Upphävda i det här draget" className="mt-2 space-y-1 text-muted">
            {revokedNow.map((fact) => (
              <li key={fact.id} className="flex flex-wrap items-baseline gap-x-3">
                <span className="min-w-0 wrap-anywhere line-through">{fact.text}</span>
                <button
                  type="button"
                  onClick={() => onRestore(fact.id)}
                  className="text-sm underline underline-offset-4 hover:text-accent"
                >
                  Ångra upphävandet
                </button>
              </li>
            ))}
          </ul>
        )}
        {facts.length > VISIBLE && (
          <button
            type="button"
            aria-expanded={showAll}
            onClick={() => setShowAll(!showAll)}
            className="mt-2 font-mono text-sm text-accent underline underline-offset-4"
          >
            {showAll ? 'Visa färre' : `Visa alla (${facts.length})`}
          </button>
        )}
      </div>
    </section>
  )
}

export default SituationFacts
