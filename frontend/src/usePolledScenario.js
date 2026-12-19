import { useCallback, useEffect, useRef, useState } from 'react'
import { getRevision } from './api.js'

export const POLL_TIME = 3000 // millisekunder

// Handlingar som har avgjorts och kort som har dragits sedan förra hämtningen.
function findNews(before, after) {
  const wasDecided = (id) => before.actions.some((old) => old.id === id && old.success !== null)
  const wasDrawn = (id) => before.cards.some((old) => old.id === id)
  return [
    ...after.actions
      .filter(({ id, success }) => success !== null && !wasDecided(id))
      .map(({ id }) => `action-${id}`),
    ...after.cards.filter(({ id }) => !wasDrawn(id)).map(({ id }) => `card-${id}`),
  ]
}

// Frågar efter revision var tredje sekund och hämtar scenariot bara när den har ändrats.
// fetchScenario måste vara samma funktion varje gång. Används av projektorn och spelarvyn.
// news är det som hände medan sidan var öppen. Bara det animeras, inte allt efter F5.
// gone är sant när servern svarar 404: omgången är borttagen. Då slutar frågorna.
// refresh() kontrollerar direkt, till exempel när spelaren har sparat något.
export function usePolledScenario(scenarioId, fetchScenario) {
  const [{ scenario, news }, setShown] = useState({ scenario: null, news: [] })
  const [error, setError] = useState(null)
  const [gone, setGone] = useState(false)
  const checkNow = useRef(null)

  useEffect(() => {
    let timer
    let stopped = false
    let current = null
    let asked = 0 // numrerar frågorna, så att ett sent svar inte ersätter ett nyare
    let shown = 0

    async function check() {
      const number = ++asked
      try {
        const { revision } = await getRevision(scenarioId)
        if (revision !== current?.revision) {
          const next = await fetchScenario(scenarioId)
          if (stopped || number < shown || next.revision === current?.revision) return
          shown = number
          const fresh = current ? findNews(current, next) : []
          current = next
          setShown((old) => ({ scenario: next, news: [...old.news, ...fresh] }))
        }
        if (!stopped) setError(null)
      } catch (err) {
        if (stopped) return
        if (err.status === 404) {
          stopped = true // inget mer att fråga efter
          setGone(true)
        } else {
          setError(err)
        }
      }
    }

    async function poll() {
      await check()
      if (!stopped) timer = setTimeout(poll, POLL_TIME)
    }

    checkNow.current = check
    poll()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [scenarioId, fetchScenario])

  const refresh = useCallback(() => checkNow.current(), [])
  return { scenario, news, error, gone, refresh }
}
