import { useCallback, useEffect, useRef, useState } from 'react'
import { getAiStatus, getRevision, getScenario, refreshScenario } from './api.js'
import { POLL_TIME } from './usePolledScenario.js'

// Hämtar scenariot till spelledarvyn och håller det aktuellt.
export function useGmScenario(scenarioId) {
  const [scenario, setScenario] = useState(null) // null = inte hämtat än
  const [error, setError] = useState(null)
  const [gone, setGone] = useState(false) // sant när omgången är borttagen
  const requestSeq = useRef(0)

  useEffect(() => {
    let stopped = false
    const seq = ++requestSeq.current
    getScenario(scenarioId)
      .then((next) => {
        if (!stopped && seq === requestSeq.current) setScenario(next)
      })
      .catch((err) => {
        if (stopped) return
        if (err.status === 404) setGone(true)
        else setError(err.message)
      })
    return () => {
      stopped = true
    }
  }, [scenarioId])

  // Spelarna skriver på sina egna datorer, så vyn frågar efter ändringar var tredje sekund.
  // Rekursiv setTimeout + sekvensnummer förhindrar överlappande anrop och att sena svar skriver över nyare.
  const shownRevision = scenario?.revision
  useEffect(() => {
    if (shownRevision === undefined || gone) return
    let stopped = false
    let timer = null

    async function poll() {
      const seq = ++requestSeq.current
      try {
        const { revision } = await getRevision(scenarioId)
        if (stopped || seq !== requestSeq.current) return
        if (revision !== shownRevision) {
          const next = await refreshScenario(scenarioId)
          if (!stopped && seq === requestSeq.current) setScenario(next)
          return
        }
      } catch (err) {
        if (!stopped && err.status === 404) {
          setGone(true)
          return
        }
      }
      if (!stopped) timer = setTimeout(poll, POLL_TIME)
    }

    timer = setTimeout(poll, POLL_TIME)
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [scenarioId, shownRevision, gone])

  // Gör en ändring och hämtar sedan scenariot på nytt, så att vyn visar det som är sparat.
  async function runAndReload(change) {
    setError(null)
    try {
      await change()
      const seq = ++requestSeq.current
      const next = await getScenario(scenarioId)
      if (seq === requestSeq.current) setScenario(next)
      return true
    } catch (err) {
      setError(err.message)
      return false
    }
  }

  return { scenario, error, setError, gone, runAndReload }
}

// Modellen och kostnaden till AiContext. Hämtas vid start, efter AI-anrop och vid ändringar när AI är på.
// revision är undefined tills scenariot är hämtat.
export function useAiStatus(scenarioId, revision) {
  const [status, setStatus] = useState(null)
  const [calls, setCalls] = useState(0) // ökar efter varje fråga till AI:n
  const offGlobally = useRef(false)
  const refresh = useCallback(() => {
    offGlobally.current = false
    setCalls((count) => count + 1)
  }, [])

  useEffect(() => {
    offGlobally.current = false
  }, [scenarioId])

  useEffect(() => {
    if (revision === undefined) return
    if (offGlobally.current && calls === 0) return
    let stopped = false
    getAiStatus(scenarioId)
      .then((next) => {
        if (stopped) return
        offGlobally.current = Boolean(next?.off_reason)
        setStatus(next)
      })
      .catch(() => {}) // priset saknas då, men spelet fungerar
    return () => {
      stopped = true
    }
  }, [scenarioId, revision, calls])

  return { status, refresh }
}
