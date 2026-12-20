// agy
import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import GuideContent from './GuideContent.jsx'

// Utskriftsvänligt spelarblad på en stående A4-sida, se print-sheet i index.css.
// Får bara scenariots titel, analysfråga och texten från SPELARBLAD.md – aldrig dolda mål eller koder.
function PrintSheet({ sheet, onDone }) {
  useEffect(() => {
    const oldTitle = document.title
    document.title = `${sheet.title}, spelarblad`
    window.addEventListener('afterprint', onDone)
    // Avbryts om komponenten tas bort direkt. React monterar den två gånger under utveckling.
    const timer = setTimeout(() => window.print())
    return () => {
      clearTimeout(timer)
      window.removeEventListener('afterprint', onDone)
      document.title = oldTitle
    }
  }, [sheet, onDone])

  return createPortal(
    <article className="print-sheet">
      <header className="mb-4 border-b-2 border-black pb-3">
        <p className="font-mono text-xs tracking-widest uppercase">Krigsspelsledaren</p>
        <h1 className="mt-1 font-mono text-2xl font-bold">{sheet.title}</h1>
        {sheet.question && (
          <p className="mt-2 text-sm">
            <strong>Analysfråga:</strong> {sheet.question}
          </p>
        )}
      </header>
      <GuideContent markdown={sheet.markdown} compact />
    </article>,
    document.body,
  )
}

export default PrintSheet
