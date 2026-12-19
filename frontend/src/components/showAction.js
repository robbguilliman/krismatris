// Adressens #-del väljer sida i appen, så länkarna i efterhandsanalysen rullar till handlingen
// i stället för att byta adress.
export function showAction(actionId) {
  const element = document.getElementById(`action-${actionId}`)
  element.scrollIntoView({ block: 'center' })
  element.focus({ preventScroll: true }) // ramen visar vilken handling det är
}
