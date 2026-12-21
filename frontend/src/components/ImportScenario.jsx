import { useEffect, useRef, useState } from 'react'
import { importScenario, previewImport } from '../api.js'
import AiInstruction from './AiInstruction.jsx'
import Button from './Button.jsx'
import ImportChecklist from './ImportChecklist.jsx'
import ImportReview from './ImportReview.jsx'
import SectionTitle from './SectionTitle.jsx'

const MAX_BYTES = 200_000 // samma gräns som i backend
const DOWNLOAD =
  'inline-block border border-line px-3 py-1 font-mono text-sm text-accent hover:border-accent'
const STEP = 'font-mono text-lg font-bold'

// Steg för steg: vad som behövs, hur det skrivs, och en granskning innan det blir en mall.
// focusCount ökar varje gång någon trycker på "Importera scenario". Importen ger en mall.
// onSaved hämtar mallarna på nytt, och onStart(key) startar en omgång och öppnar den.
function ImportScenario({ focusCount, onSaved, onStart, onClose }) {
  const [text, setText] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [saved, setSaved] = useState(null) // mallen som just skapades
  const [review, setReview] = useState(null) // { content, preview } medan underlaget granskas
  const [customMap, setCustomMap] = useState(null) // agy: { imageId, overlay } vid egen kartbild
  const panelRef = useRef(null)
  const fileRef = useRef(null)

  useEffect(() => {
    panelRef.current.scrollIntoView({ block: 'start' })
    panelRef.current.focus({ preventScroll: true })
  }, [focusCount])

  const showTop = () => panelRef.current.scrollIntoView({ block: 'start' })

  // content är den inklistrade texten eller en fil, som en Blob.
  async function startReview(content) {
    if (content.size > MAX_BYTES) {
      setError('Underlaget är för stort, högst 200 kB')
      return
    }
    setError(null)
    setSaved(null)
    setBusy(true)
    try {
      const preview = await previewImport(content)
      setReview({ content, preview })
      setCustomMap(
        preview.package.map_image_id
          ? { imageId: preview.package.map_image_id, overlay: preview.package.map_overlay || 'none' }
          : null,
      )
      showTop()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  // Utgår alltid från underlaget, så att inget går förlorat när man provar flera kartor.
  async function handlePickMap(mapId) {
    setError(null)
    setBusy(true)
    try {
      if (mapId === 'custom') {
        const overlay = customMap?.overlay || 'blank'
        const preview = await previewImport(review.content, overlay === 'none' ? null : overlay)
        setReview({ ...review, preview })
        setCustomMap({ imageId: customMap?.imageId ?? null, overlay })
      } else {
        const preview = await previewImport(review.content, mapId)
        setReview({ ...review, preview })
        setCustomMap(null)
      }
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  // agy: Uppdaterar egen kartbild och/eller rutnätslager i importgranskningen.
  async function handleCustomMap({ mapImageId, mapOverlay }) {
    setError(null)
    setBusy(true)
    try {
      if (mapOverlay !== customMap?.overlay) {
        const preview = await previewImport(
          review.content,
          mapOverlay === 'none' ? null : mapOverlay,
        )
        setReview({ ...review, preview })
      }
      setCustomMap({ imageId: mapImageId, overlay: mapOverlay })
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  function packageToSave() {
    const base = review.preview.package
    if (!customMap?.imageId) return { ...base, map_image_id: null, map_overlay: 'none' }
    if (customMap.overlay === 'none') {
      const freeTokens = base.actors.map((actor, index) => ({
        label: actor.name.slice(0, 40),
        actor: actor.name,
        zone: null,
        x: 18 + index * 12,
        y: index % 2 === 0 ? 32 : 64,
        confirmed: true,
      }))
      return {
        ...base,
        map_template: 'blank',
        map_image_id: customMap.imageId,
        map_overlay: 'none',
        zones: [],
        tokens: freeTokens,
      }
    }
    return {
      ...base,
      map_template: customMap.overlay,
      map_image_id: customMap.imageId,
      map_overlay: customMap.overlay,
      zones: [],
    }
  }

  async function handleSave() {
    setError(null)
    setBusy(true)
    try {
      setSaved(await importScenario(new Blob([JSON.stringify(packageToSave())])))
      setReview(null)
      setCustomMap(null)
      setText('')
      showTop()
      await onSaved()
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  function handleEdit() {
    setReview(null)
    setCustomMap(null)
    setError(null)
    showTop()
  }

  async function handleStart() {
    setError(null)
    setBusy(true)
    try {
      await onStart(saved.key)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  function handleFile(event) {
    const [file] = event.target.files
    event.target.value = '' // så att samma fil går att välja igen när den är rättad
    if (file) startReview(file)
  }

  if (review) {
    return (
      <section
        ref={panelRef}
        tabIndex={-1}
        aria-label="Importera scenario"
        className="panel p-6 outline-none"
      >
        <ImportReview
          preview={review.preview}
          customMap={customMap}
          busy={busy}
          error={error}
          onPickMap={handlePickMap}
          onCustomMap={handleCustomMap}
          onSave={handleSave}
          onEdit={handleEdit}
        />
      </section>
    )
  }

  return (
    <section
      ref={panelRef}
      tabIndex={-1}
      aria-label="Importera scenario"
      className="panel space-y-8 p-6 outline-none"
    >
      <div>
        <SectionTitle>Importera scenario</SectionTitle>
        <p className="max-w-3xl">
          Beskriv ert scenario med vanlig text, så bygger appen en mall med karta, kort och aktörer.
          Den går att spela flera gånger. Ni behöver ingen teknisk kunskap. Den som beställer spelet
          kan fylla i underlaget själv, och spelledaren importerar det.
        </p>
      </div>

      {saved && (
        <div
          role="status"
          className="flex flex-wrap items-center gap-4 border border-accent bg-accent/10 p-4"
        >
          <p>
            Mallen <strong>{saved.title}</strong> är sparad och finns under Mallar.
          </p>
          <Button type="button" disabled={busy} onClick={handleStart}>
            Starta omgång
          </Button>
        </div>
      )}

      <div className="space-y-3">
        <h3 className={STEP}>1. Det här behöver ni ha med</h3>
        <ImportChecklist />
      </div>

      <div className="space-y-3">
        <h3 className={STEP}>2. Fyll i underlaget</h3>
        <div className="grid items-start gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <p>
              Ladda ner underlaget och öppna det i Anteckningar, Word eller liknande. Alla rubriker
              finns redan. Skriv efter kolon, så här:
            </p>
            <pre className="border border-line bg-night p-3 text-sm whitespace-pre-wrap">
              {'AKTÖR 1\nNamn: Vattenbolaget\nFärg: turkos\nMål: Laga ledningen'}
            </pre>
            <ul className="list-disc space-y-1 pl-5 text-sm">
              <li>Behöver ni en till, kopiera rubriken med sina fält.</li>
              <li>Lämna det ni inte behöver tomt.</li>
              <li>Rader som börjar med &gt; är hjälp och kan stå kvar.</li>
            </ul>
            <div className="flex flex-wrap gap-3">
              <a href="/mallar/underlag.txt" download="underlag.txt" className={DOWNLOAD}>
                Ladda ner underlaget
              </a>
              <a href="/mallar/exempel.txt" download="exempel.txt" className={DOWNLOAD}>
                Ladda ner ett ifyllt exempel
              </a>
            </div>
          </div>
          <AiInstruction draft={text} />
        </div>
      </div>

      <form
        className="space-y-3"
        onSubmit={(event) => {
          event.preventDefault()
          startReview(new Blob([text]))
        }}
      >
        <h3 className={STEP}>3. Importera</h3>
        <label className="block">
          <span className="text-sm text-muted">
            Klistra in hela det ifyllda underlaget, eller välj en fil. Formatet är vanlig text
            (.txt). Filer från Exportera scenario (.json) fungerar också. Ni får granska resultatet
            innan något sparas.
          </span>
          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={10}
            aria-label="Ifyllt underlag"
            className="mt-1 block w-full border border-line bg-night px-3 py-2"
          />
        </label>
        {error && (
          <div role="alert" className="border border-red-400 p-3 text-sm">
            <p className="font-bold text-red-400">Det gick inte. Rätta det här:</p>
            {/* Servern skriver ett fel per rad */}
            <p className="wrap-anywhere whitespace-pre-line">{error}</p>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={busy || !text.trim()}>
            Granska underlaget
          </Button>
          <Button
            secondary
            type="button"
            disabled={busy}
            onClick={() => fileRef.current.click()}
          >
            Välj fil
          </Button>
          <Button secondary type="button" onClick={onClose}>
            Stäng
          </Button>
          <input
            ref={fileRef}
            type="file"
            accept=".txt,.md,.json,text/plain,application/json"
            aria-label="Scenariofil"
            onChange={handleFile}
            className="hidden"
          />
        </div>
        <p className="text-sm text-muted">
          Underlaget kan innehålla dolda mål – dela det inte med spelarna.
        </p>
      </form>
    </section>
  )
}

export default ImportScenario
