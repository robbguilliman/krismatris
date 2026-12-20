import { createContext, useContext } from 'react'

// AI:ns inställningar och priser för knapparna längre ner på sidan. ScenarioView och NewScenario
// hämtar dem. status är null tills svaret har kommit. refresh hämtar kostnaden på nytt efter ett anrop.
export const AiContext = createContext({ status: null, refresh: () => {} })

export const useAi = () => useContext(AiContext)

// 50 blir "50 kr", 0.2 blir "20 öre" och 3.456 blir "3,46 kr".
export function formatKr(kronor) {
  if (kronor === 0) return '0 kr'
  if (kronor < 0.01) return 'under 1 öre'
  if (kronor < 0.995) return `${Math.round(kronor * 100)} öre`
  if (Number.isInteger(kronor)) return `${kronor} kr`
  return `${kronor.toFixed(2).replace('.', ',')} kr`
}

// Sant när AI-knapparna ska döljas: omgången har valt Ingen AI, eller AI:n är av i hela appen.
export const isAiOff = (status) =>
  status !== null && (status.model === 'none' || status.off_reason !== null)

export const isBudgetSpent = (status) => status !== null && status.month_cost >= status.budget
