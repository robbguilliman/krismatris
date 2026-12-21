// agy: Verktyg, färger och maxgräns för taktisk kartritning.

export const DRAW_TOOLS = [
  { id: 'arrow', label: 'Pil', hint: 'Dra från start till mål på kartan.' },
  { id: 'line', label: 'Spärrlinje', hint: 'Dra en streckad avspärrning eller gräns.' },
  { id: 'circle', label: 'Område', hint: 'Dra från mitten och utåt för att ringa in ett område.' },
  { id: 'cross', label: 'Kryss ✕', hint: 'Klicka på kartan för att märka ut en avstängd eller utslagen punkt.' },
  { id: 'erase', label: 'Ta bort', hint: 'Klicka på en ritning på kartan för att ta bort den.' },
]

export const DRAW_COLORS = [
  { hex: '#ef4444', name: 'Röd (hot / utslaget)' },
  { hex: '#eab308', name: 'Gul (varning / störning)' },
  { hex: '#38bdf8', name: 'Cyan (samband / flöde)' },
  { hex: '#22c55e', name: 'Grön (säkrat / öppet)' },
]

export const MAX_ANNOTATIONS = 15
