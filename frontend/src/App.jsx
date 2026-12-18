import { useEffect, useState } from 'react'
import { getHealth } from './api.js'

function App() {
  const [status, setStatus] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getHealth()
      .then((data) => setStatus(data.status))
      .catch((err) => setError(err.message))
  }, [])

  return (
    <main className="min-h-screen bg-neutral-950 p-8 text-neutral-100">
      <h1 className="font-mono text-3xl">Krigsspelsledaren</h1>
      {!status && !error && <p className="mt-4">Kontaktar backend</p>}
      {status && <p className="mt-4 text-green-400">Backend: {status}</p>}
      {error && <p className="mt-4 text-red-400">Backend: inte ok. {error}</p>}
    </main>
  )
}

export default App
