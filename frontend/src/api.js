// Alla anrop till backend samlas här. Adresserna är relativa: Vite-proxyn
// skickar /api vidare till FastAPI på port 8000.

async function request(path, options) {
  const response = await fetch(`/api${path}`, options)
  if (!response.ok) {
    throw new Error(`Servern svarade med fel ${response.status}`)
  }
  return response.json()
}

export function getHealth() {
  return request('/health')
}
