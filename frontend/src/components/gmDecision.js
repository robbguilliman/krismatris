export const MINUS = [-3, -2, -1]
export const PLUS = [1, 2, 3]

export const NO_DECISION = { adjustment: 0, outcome: null, reason: '' }

// Justeringen i en låst bedömning från servern, eller inget ingrepp.
export const readDecision = (assessment) =>
  assessment?.gm_adjustment
    ? { adjustment: assessment.gm_adjustment, outcome: null, reason: assessment.decision_reason }
    : NO_DECISION

// Fälten som servern vill ha, eller inga alls om spelledaren inte ingriper.
export function decisionFields({ adjustment, outcome, reason }) {
  if (adjustment !== 0) return { gm_adjustment: adjustment, decision_reason: reason }
  if (outcome) return { forced_outcome: outcome, decision_reason: reason }
  return {}
}
