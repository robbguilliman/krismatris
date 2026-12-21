// "Stormen över Västerö" blir stormen-över-västerö.json.
export const fileName = (title, ending) =>
  `${title.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '') || 'scenario'}.${ending}`

// Laddar ner text som en fil. type är till exempel text/plain.
export function saveFile(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  // agy: dröj lite innan URL:en frigörs så Firefox alltid hinner starta nedladdningen
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
