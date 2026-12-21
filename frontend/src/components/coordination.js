// agy: Hjälpfunktion för samordnade handlingar i ett drag.
// Returnerar null om handlingen inte har valt någon samordningspartner.
// Annars { target, mutual }:
//   - target: aktörsobjektet som valdes
//   - mutual: true om target också har valt den här aktören i samma drag (när handlingarna är avslöjade).

export function coordinationInfo(action, turnActions = [], actors = [], revealed = true) {
  const targetId = action?.coordinated_with_actor_id
  if (!targetId) return null
  const target = actors.find((actor) => actor.id === targetId)
  if (!target) return null
  const mutual =
    revealed &&
    turnActions.some(
      (other) =>
        other.actor_id === target.id &&
        other.turn === action.turn &&
        other.coordinated_with_actor_id === action.actor_id,
    )
  return { target, mutual, revealed }
}
