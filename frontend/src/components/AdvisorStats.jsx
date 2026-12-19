import { useState } from 'react'
import { getAdvisorStats, getJudgments } from '../api.js'
import { MODES } from '../features.js'
import { fileName, saveFile } from './saveFile.js'

const LINK = 'text-sm text-accent underline underline-offset-4'
const FEW = 10 // färre bedömningar än så säger för lite

// Hur ofta spelledaren höll med AI-rådgivaren i mallens omgångar. Hämtas först vid klick, för det
// kräver spelledarkoden och startsidan är öppen för alla.
function AdvisorStats({ template }) {
  const [stats, setStats] = useState(null) // null = stängd
  const [error, setError] = useState(null)

  async function run(work) {
    setError(null)
    try {
      await work()
    } catch (err) {
      setError(err.message)
    }
  }

  // JSONL: en bedömning per rad.
  async function download() {
    const lines = (await getJudgments(template.key)).map((item) => `${JSON.stringify(item)}\n`)
    saveFile(fileName(`${template.title} ai-bedömningar`, 'jsonl'), lines.join(''), 'application/x-ndjson')
  }

  const judged = stats ? Object.values(stats.modes).reduce((sum, mode) => sum + mode.judged, 0) : 0

  return (
    <div className="space-y-2 border-t border-line pt-3">
      <button
        type="button"
        className={LINK}
        aria-expanded={stats !== null}
        onClick={() =>
          run(async () => setStats(stats ? null : await getAdvisorStats(template.key)))
        }
      >
        Hur ofta höll ni med AI:n?
      </button>
      {stats && (
        <div className="space-y-2 text-sm">
          {judged === 0 && <p>Inga bedömningar att jämföra än.</p>}
          {judged > 0 && (
            <dl className="space-y-1">
              {MODES.filter(({ id }) => stats.modes[id].judged > 0).map(({ id, name }) => {
                const { judged: count, agreed } = stats.modes[id]
                return (
                  <div key={id} className="flex flex-wrap gap-x-2">
                    <dt className="font-mono font-bold">{name}:</dt>
                    <dd>
                      samma bedömning {agreed} av {count} gånger ({Math.round((agreed / count) * 100)} %)
                      {count < FEW && '. För få för att säga något säkert.'}
                    </dd>
                  </div>
                )
              })}
            </dl>
          )}
          <p className="text-muted">
            Samma bedömning betyder lika många starka argument på båda sidor.
            {stats.forced > 0 && ` Avgjorda utan tärning räknas inte: ${stats.forced}.`}
          </p>
          {judged + stats.forced > 0 && (
            <div className="space-y-1">
              <button type="button" className={LINK} onClick={() => run(download)}>
                Ladda ner bedömningarna
              </button>
              <p className="text-muted">
                Filen innehåller spelarnas handlingar och AI:ns motiveringar, men inga koder.
              </p>
            </div>
          )}
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default AdvisorStats
