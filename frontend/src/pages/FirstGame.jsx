// agy
import { useEffect, useState } from 'react'
import { getFirstGameGuide } from '../api.js'
import Button from '../components/Button.jsx'
import GuideContent from '../components/GuideContent.jsx'

// Läsbar sida för FORSTA-SPELET.md, nås från länken "Ditt första spel" på startsidan.
function FirstGame() {
  const [markdown, setMarkdown] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let active = true
    getFirstGameGuide()
      .then((data) => active && setMarkdown(data.markdown))
      .catch((err) => active && setError(err.message))
    return () => {
      active = false
    }
  }, [])

  return (
    <main className="guide-print mx-auto max-w-3xl space-y-6">
      <div className="no-print flex flex-wrap items-center justify-between gap-4 border-b border-line pb-4">
        <a
          href="#/"
          className="font-mono text-sm text-accent underline underline-offset-4 hover:text-ink"
        >
          Tillbaka till startsidan
        </a>
        {markdown && (
          <Button secondary type="button" onClick={() => window.print()}>
            Skriv ut
          </Button>
        )}
      </div>

      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
      {!markdown && !error && <p className="text-muted">Hämtar guiden</p>}
      {markdown && (
        <article className="panel p-6 sm:p-8 print:border-0 print:bg-white print:p-0">
          <GuideContent markdown={markdown} />
        </article>
      )}
    </main>
  )
}

export default FirstGame
