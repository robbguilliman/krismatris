// +1 eller −1, med riktigt minustecken.
export const formatModifier = (value) => (value < 0 ? `−${-value}` : `+${value}`)

// Kortens sammanlagda effekt för en aktör. Kort utan aktör gäller alla.
export const cardEffectFor = (actorId, cards) =>
  cards
    .filter((card) => card.actor_id === null || card.actor_id === actorId)
    .reduce((sum, card) => sum + card.modifier, 0)
