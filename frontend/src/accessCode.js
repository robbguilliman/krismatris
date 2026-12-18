// Koderna som avgör rollen. Servern kontrollerar dem, här sparas de bara.
// sessionStorage gäller en flik, så att flera spelare kan testas i samma webbläsare.
// localStorage gäller hela webbläsaren, så att spelledaren bara skriver koden en gång.
const PLAYER_KEY = 'playerCode'
const GM_KEY = 'gmCode'

// Spelarkoden går först: en flik som öppnats med en spelarlänk är spelarens.
export const readCode = () =>
  sessionStorage.getItem(PLAYER_KEY) ?? localStorage.getItem(GM_KEY) ?? ''

export const savePlayerCode = (code) => sessionStorage.setItem(PLAYER_KEY, code)

export function saveGmCode(code) {
  sessionStorage.removeItem(PLAYER_KEY) // fliken är spelledarens från och med nu
  localStorage.setItem(GM_KEY, code)
}
