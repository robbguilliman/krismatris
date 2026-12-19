// Klassen för en del som hör till en flik. På en bred skärm syns allt, på en smal bara den valda
// fliken. Delen döljs men tas inte bort, så att text som någon har börjat skriva finns kvar.
export const tabClass = (active, id) => (active === id ? '' : 'max-lg:hidden')
