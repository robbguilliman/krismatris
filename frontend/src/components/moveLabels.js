// Lägger till markörens namn på varje förflyttning.
export const withLabels = (moves, tokens) =>
  moves.map((move) => ({
    ...move,
    label: tokens.find((token) => token.id === move.token_id).label,
  }))
