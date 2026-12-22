// Synkar "Presentera" mellan spelledarens fönster och ett öppet projektorfönster i samma webbläsare.

export const PRESENTATION_CHANNEL = 'krigsspelsledaren-presentation'
export const PRESENTATION_RETURN_KEY = 'krigsspelsledaren-presentation-return'

export function openPresentationChannel() {
  if (typeof BroadcastChannel === 'undefined') return null
  try {
    return new BroadcastChannel(PRESENTATION_CHANNEL)
  } catch {
    return null
  }
}
