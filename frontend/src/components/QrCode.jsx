import { useEffect, useState } from 'react'
import { createQr } from '../api.js'

// En QR-kod som öppnar text, en länk, i en mobil. label beskriver den för skärmläsare.
function QrCode({ text, label }) {
  const [code, setCode] = useState(null) // { size, path }, null = inte ritad än
  const [error, setError] = useState(null)

  useEffect(() => {
    let active = true
    createQr(text)
      .then((drawn) => active && setCode(drawn))
      .catch((err) => active && setError(err.message))
    return () => {
      active = false
    }
  }, [text])

  if (error) return <p className="text-sm text-red-400">{error}</p>
  if (!code) return <p className="text-sm text-muted">Ritar koden</p>
  return (
    <svg
      viewBox={`0 0 ${code.size} ${code.size}`}
      className="w-56 max-w-full bg-white"
      shapeRendering="crispEdges"
      role="img"
      aria-label={label}
    >
      <path d={code.path} fill="black" />
    </svg>
  )
}

export default QrCode
