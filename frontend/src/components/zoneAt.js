// Zonen som punkten ligger i (x och y i procent), eller undefined utanför alla zoner.
// Samma regel som zone_at i backend/zones.py. Zonerna själva kommer från backend.
export const zoneAt = (zones, { x, y }) =>
  zones.find((zone) => x >= zone.left && x <= zone.right && y >= zone.top && y <= zone.bottom)
