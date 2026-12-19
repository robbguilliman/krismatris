import { useCallback, useEffect, useState } from 'react'
import { getAiStatus, getRevision, getScenario, refreshScenario } from './api.js'
import { POLL_TIME } from './usePolledScenario.js'

// Hämtar scenariot till spelledarvyn och håller det aktuellt.
export function useGmScenario(scenarioId) {
  const [scenario, setScenario] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)
  const [gone, setGone] = useState(false) // sant när omgången är borttagen

  useEffect(() => {
    getScenario(scenarioId)
      .then(setScenario)
      .catch((err) => (err.status === 404 ? setGone(true) : setError(err.message)))
  }, [scenarioId])

  // Spelarna skriver på sina egna datorer, så vyn frågar efter ändringar var tredje sekund.
  // Det du håller på att skriva finns kvar, för formulären sparar sin text själva.
  const shownRevision = scenario?.revision
  useEffect(() => {
    if (shownRevision === undefined || gone) return
    let stopped = false // true när ett nyare läge visas eller sidan stängs
    const timer = setInterval(async () => {
      try {
        const { revision } = await getRevision(scenarioId)
        if (stopped || revision === shownRevision) return
        const next = await refreshScenario(scenarioId)
        if (!stopped) setScenario(next)
      } catch (err) {
        if (!stopped && err.status === 404) setGone(true) // då slutar frågorna
        // Annars kommer nästa försök om tre sekunder. Egna ändringar visar sina fel själva.
      }
    }, POLL_TIME)
    return () => {
      stopped = true
      clearInterval(timer)
    }
  }, [scenarioId, shownRevision, gone])

  // Gör en ändring och hämtar sedan scenariot på nytt, så att vyn visar det som är sparat.
  async function runAndReload(change) {
    setError(null)
    try {
      await change()
      setScenario(await getScenario(scenarioId))
      return true
    } catch (err) {
      setError(err.message)
      return false
    }
  }

  return { scenario, error, setError, gone, runAndReload }
}

// Modellen och kostnaden till AiContext. Hämtas på nytt när revision ändras och efter varje fråga.
// revision är undefined tills scenariot är hämtat.
export function useAiStatus(scenarioId, revision) {
  const [status, setStatus] = useState(null)
  const [calls, setCalls] = useState(0) // ökar efter varje fråga till AI:n
  const refresh = useCallback(() => setCalls((count) => count + 1), [])

  useEffect(() => {
    if (revision === undefined) return
    let stopped = false
    getAiStatus(scenarioId)
      .then((next) => !stopped && setStatus(next))
      .catch(() => {}) // priset saknas då, men spelet fungerar
    return () => {
      stopped = true
    }
  }, [scenarioId, revision, calls])

  return { status, refresh }
}
