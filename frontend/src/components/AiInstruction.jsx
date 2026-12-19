import { useEffect, useState } from 'react'
import { getTemplate } from '../api.js'
import Button from './Button.jsx'
import TextField from './TextField.jsx'

// Bygger en instruktion som går att klistra in i vilken AI-tjänst som helst. Appen skickar inget
// själv. draft är det som redan är skrivet i underlaget, så att AI:n fyller i resten.
function AiInstruction({ draft }) {
  const [templates, setTemplates] = useState(null) // [instruktionen, det tomma underlaget]
  const [topic, setTopic] = useState('')
  const [copied, setCopied] = useState(false)
  const [manual, setManual] = useState(null) // texten att kopiera själv
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([getTemplate('ai-instruktion.txt'), getTemplate('underlag.txt')])
      .then(setTemplates)
      .catch((err) => setError(err.message))
  }, [])

  async function handleCopy() {
    const [instruction, blank] = templates
    const text = [
      instruction.trim(),
      topic.trim()
        ? `SCENARIOT SKA HANDLA OM\n${topic.trim()}`
        : 'Saknas ett ämne nedan: fråga mig först vad scenariot ska handla om.',
      draft.trim() && `DET HÄR HAR JAG REDAN SKRIVIT\n${draft.trim()}`,
      `UNDERLAGET ATT FYLLA I\n${blank.trim()}`,
    ]
      .filter(Boolean)
      .join('\n\n')
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setManual(null)
    } catch {
      setManual(text) // webbläsaren tillåter bara kopiering på localhost och https
    }
  }

  return (
    <div className="space-y-3 border border-line p-4">
      <h3 className="font-mono font-bold text-accent">Snabbare med AI (valfritt)</h3>
      <p className="text-sm">
        Skriv ämnet och kopiera instruktionen. Klistra in den i en AI-tjänst, till exempel Claude,
        och klistra sedan in svaret under steg 3. Har ni redan skrivit något där följer det med, så
        att AI:n bara fyller i resten.
      </p>
      <TextField
        label="Vad ska scenariot handla om?"
        value={topic}
        onChange={(value) => {
          setTopic(value)
          setCopied(false)
        }}
        placeholder="Till exempel: skogsbrand nära en mellanstor stad"
      />
      <div className="flex flex-wrap items-center gap-3">
        <Button secondary type="button" disabled={!templates} onClick={handleCopy}>
          Kopiera AI-instruktion
        </Button>
        <span role="status" className="text-sm">
          {copied && 'Kopierad. Klistra in den i AI-tjänsten.'}
        </span>
      </div>
      {error && <p className="text-sm text-red-400">{error}</p>}
      {manual && (
        <label className="block text-sm">
          Det gick inte att kopiera automatiskt. Markera texten och kopiera den.
          <textarea
            readOnly
            rows={5}
            value={manual}
            onFocus={(event) => event.target.select()}
            className="mt-1 block w-full border border-line bg-night px-3 py-2"
          />
        </label>
      )}
      <p className="text-sm text-muted">
        Läs igenom det AI:n har skrivit. Skriv inte in känsliga eller skyddsvärda uppgifter.
      </p>
    </div>
  )
}

export default AiInstruction
