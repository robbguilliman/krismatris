// Utseendet för varje källa i bildleken. Etiketten och sidfoten i ord kommer från servern. PowerPoint
// har samma val i STYLES i backend/deck_export.py.
export const SOURCES = {
  data: {
    color: 'var(--color-muted)',
    // En cylinder, som en databas.
    icon: (
      <>
        <ellipse cx="12" cy="5" rx="8" ry="3" />
        <path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5" />
        <path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" />
      </>
    ),
  },
  players: {
    color: '#8fd3c7',
    // En pratbubbla.
    icon: <path d="M3 4h18v12H11l-5 5v-5H3z" />,
  },
  ai: {
    color: '#e8b4f0',
    // En stjärna med fyra uddar.
    icon: <path d="M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6z" />,
  },
}
