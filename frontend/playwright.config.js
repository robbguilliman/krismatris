import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from '@playwright/test'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const PORT = Number(process.env.E2E_PORT ?? 8174)
const BASE_URL = `http://127.0.0.1:${PORT}`

function findPython() {
  const candidates = [
    path.resolve(HERE, '../backend/.venv/Scripts/python.exe'),
    path.resolve(HERE, '../backend/.venv/bin/python'),
  ]
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) return `"${candidate}"`
  }
  return process.platform === 'win32' ? 'python' : 'python3'
}

function findChannel() {
  if (process.env.PLAYWRIGHT_CHANNEL) return process.env.PLAYWRIGHT_CHANNEL
  if (process.platform === 'win32') {
    const edgePaths = [
      'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
      'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    ]
    if (edgePaths.some((file) => fs.existsSync(file))) return 'msedge'
  }
  return undefined
}

const channel = findChannel()

export default defineConfig({
  testDir: './e2e',
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list']],
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    ...(channel ? { channel } : {}),
  },
  webServer: {
    command: `${findPython()} e2e/server.py`,
    url: `${BASE_URL}/api/health`,
    reuseExistingServer: false,
    timeout: 30_000,
    env: {
      E2E_PORT: String(PORT),
      E2E_GM_CODE: process.env.E2E_GM_CODE ?? 'e2e-gm-code-1234',
      PYTHONUTF8: '1',
    },
  },
})
