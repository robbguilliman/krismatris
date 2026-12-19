export const MINUS = [-3, -2, -1]
export const PLUS = [1, 2, 3]

export const NO_DECISION = { adjustment: 0, outcome: null, reason: '' }

// Fälten som servern vill ha, eller inga alls om spelledaren inte ingriper.
export function decisionFields({ adjustment, outcome, reason }) {
  if (adjustment !== 0) return { gm_adjustment: adjustment, decision_reason: reason }
  if (outcome) return { forced_outcome: outcome, decision_reason: reason }
  return {}
}
