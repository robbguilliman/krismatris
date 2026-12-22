import { useEffect, useState } from 'react'
import { getNetwork } from '../api.js'

const keyFor = (scenarioId) => `krigsspel:inputMode:${scenarioId}`

function readStored(scenarioId) {
  try {
    const saved = localStorage.getItem(keyFor(scenarioId))
    return saved === 'own' || saved === 'local' ? saved : null
  } catch {
    return null
  }
}

// 'own' = spelarna lämnar in på egna skärmar (#/spela).
// 'local' = spelledaren/sekreteraren skriver in handlingarna direkt på den här skärmen.
// detectLocalOnly låter spelledarvyn förvälja 'local' när appen körs utan spelarnätverk.
export function useInputMode(scenarioId, { detectLocalOnly = false } = {}) {
  const [choice, setChoice] = useState(() => readStored(scenarioId))
  const [localOnly, setLocalOnly] = useState(false)

  useEffect(() => {
    if (!detectLocalOnly || choice !== null) return undefined
    let active = true
    getNetwork().then(
      (network) => {
        if (active && network?.local_only) setLocalOnly(true)
      },
      () => {},
    )
    return () => {
      active = false
    }
  }, [detectLocalOnly, choice])

  const mode = choice ?? (localOnly ? 'local' : 'own')

  function setMode(next) {
    setChoice(next)
    try {
      localStorage.setItem(keyFor(scenarioId), next)
    } catch {
      // Privat surfläge eller begränsat lagringsutrymme — valet gäller ändå under passet.
    }
  }

  return [mode, setMode]
}
