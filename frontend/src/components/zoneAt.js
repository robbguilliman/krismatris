// Zonen som punkten ligger i (x och y i procent), eller undefined utanför alla zoner.
// Samma regel som zone_at i backend/zones.py. Zonerna själva kommer från backend.
// Går zonernas ytor in i varandra, som hexagonernas, gäller den med närmast mitt.
export function zoneAt(zones, { x, y }) {
  const distance = (zone) =>
    ((x - (zone.left + zone.right) / 2) * 10) ** 2 + ((y - (zone.top + zone.bottom) / 2) * 8) ** 2

  return zones
    .filter((zone) => x >= zone.left && x <= zone.right && y >= zone.top && y <= zone.bottom)
    .reduce((best, zone) => (best && distance(best) <= distance(zone) ? best : zone), undefined)
}

// Zonens namn, och vad närvaro där är ett argument för om scenariot har sagt det.
export const zoneHint = (zone) => (zone.supports ? `stöder argument om ${zone.supports}` : '')
export const describeZone = (zone, separator = ', ') =>
  [zone.name, zoneHint(zone)].filter(Boolean).join(separator)

// Zonens yta i kartans enheter. Rutan är 1000 x 800, så 10 enheter i x är 1 % av bredden.
export const zoneArea = (zone) => ({
  x: zone.left * 10,
  y: zone.top * 8,
  width: (zone.right - zone.left) * 10,
  height: (zone.bottom - zone.top) * 8,
})
