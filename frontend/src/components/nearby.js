// Radarns räckvidd i procent av kartans bredd.
export const RADAR_RADIUS = 20

const MAP_RATIO = 0.8 // kartans höjd delad med bredden

// Alla markörer inom radarns räckvidd från token, den närmaste först.
export function nearbyTokens(token, tokens) {
  const distance = (other) => Math.hypot(other.x - token.x, (other.y - token.y) * MAP_RATIO)
  return tokens
    .filter((other) => other.id !== token.id && distance(other) <= RADAR_RADIUS)
    .sort((a, b) => distance(a) - distance(b))
}
