// Formaterar osparad text från formulär så spelaren kan läsa upp eller kopiera den
// om draget gick vidare medan hen skrev.

export function formatActionDraft(fields) {
  if (!fields) return ''
  const parts = [
    fields.description?.trim() && `Handling: ${fields.description.trim()}`,
    fields.desired_result?.trim() && `Önskat resultat: ${fields.desired_result.trim()}`,
    fields.pro_arguments?.trim() && `Argument för: ${fields.pro_arguments.trim()}`,
  ].filter(Boolean)
  return parts.join('\n\n')
}

export function formatReflectionDraft(draft, others) {
  if (!draft) return ''
  const parts = [
    draft.intent?.trim() && `Vad ville ni uppnå?\n${draft.intent.trim()}`,
    ...others.map((actor) => {
      const text = draft.beliefs?.[actor.id]?.trim()
      return text && `Vad trodde ni att ${actor.name} ville?\n${text}`
    }),
    draft.surprise?.trim() && `Vad överraskade er?\n${draft.surprise.trim()}`,
  ].filter(Boolean)
  return parts.join('\n\n')
}
