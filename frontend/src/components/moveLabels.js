// Lägger till markörens namn på varje förflyttning, och om markören är dold för de andra.
export const withLabels = (moves, tokens) =>
  moves.map((move) => {
    const { label, confirmed } = tokens.find((token) => token.id === move.token_id)
    return { ...move, label: confirmed ? label : `${label} (obekräftad)` }
  })
