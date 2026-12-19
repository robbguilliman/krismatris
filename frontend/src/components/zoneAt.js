// Zonen som punkten ligger i (x och y i procent), eller undefined utanför alla zoner.
// Samma regel som zone_at i backend/zones.py. Zonerna själva kommer från backend.
export const zoneAt = (zones, { x, y }) =>
  zones.find((zone) => x >= zone.left && x <= zone.right && y >= zone.top && y <= zone.bottom)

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
