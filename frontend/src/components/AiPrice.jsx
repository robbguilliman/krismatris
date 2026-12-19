import { formatKr, isBudgetSpent, useAi } from '../aiContext.js'

// Raden under en AI-knapp: vad nästa klick kostar, och vad det senaste kostade.
// kind är en av AiKind i backend/ai_cost.py. paid är kostnaden i kronor, eller null innan något är frågat.
function AiPrice({ kind, paid }) {
  const { status } = useAi()
  if (!status) return null
  if (isBudgetSpent(status)) {
    return (
      <p className="text-sm text-muted">
        Månadstaket för AI är nått. Det ändras i backend/.env.
      </p>
    )
  }

  const model = status.models.find(({ key }) => key === status.model)
  if (!model) return null // spelledaren har valt Ingen AI
  const price = model.prices[kind]
  return (
    <p className="text-sm text-muted">
      {paid !== null && `Kostade ${formatKr(paid)}. `}
      {model.name}: ca {formatKr(price.typical)} per klick, högst {formatKr(price.most)}.
    </p>
  )
}

export default AiPrice
