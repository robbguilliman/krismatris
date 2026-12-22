import { expect } from '@playwright/test'

export const GM_CODE = process.env.E2E_GM_CODE ?? 'e2e-gm-code-1234'

// Samlar konsolfel och ohanterade sidfel. Anropa assertClean() i slutet av varje test.
export function watchErrors(page, label = 'page') {
  const errors = []
  page.on('pageerror', (err) => errors.push(`[${label} pageerror] ${err.message}`))
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(`[${label} console.error] ${msg.text()}`)
    }
  })
  return {
    assertClean() {
      expect(errors, `Oväntade fel i ${label}:\n${errors.join('\n')}`).toEqual([])
    },
  }
}

export async function loginAsGm(page) {
  await page.goto(`/#/start/${GM_CODE}`)
  await expect(page.getByRole('heading', { name: 'Mallar' })).toBeVisible()
}

export async function apiJson(request, method, url, { code = GM_CODE, data } = {}) {
  const response = await request.fetch(url, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(code ? { 'X-Access-Code': code } : {}),
    },
    ...(data !== undefined ? { data } : {}),
  })
  const text = await response.text()
  const body = text ? JSON.parse(text) : null
  expect(response.ok(), `${method} ${url} -> ${response.status()}: ${text}`).toBeTruthy()
  return body
}
