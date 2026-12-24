import { expect, test } from '@playwright/test'
import { apiJson, watchErrors } from './helpers.js'

// Spelarna sitter ofta med mobilen. Det här testet spelar spelarens del av ett drag i 390 px
// bredd: lämna in en handling, titta på kartan och skriva ett motargument. Grundläge, som i ett
// första spel.

// Sidan får aldrig gå att rulla i sidled, då hamnar knappar och text utanför skärmen.
async function expectNoSideScroll(page, where) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `sidan går att rulla i sidled (${where})`).toBeLessThanOrEqual(0)
}

test('spelaren lämnar in, ser kartan och skriver motargument i mobilstorlek', async ({
  browser,
  request,
}) => {
  const run = await apiJson(request, 'POST', '/api/templates/vastero/start', {
    data: { mode: 'grund' },
  })
  const invites = await apiJson(request, 'GET', `/api/scenarios/${run.id}/invites`)

  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
  })
  const page = await context.newPage()
  const errors = watchErrors(page, 'mobil')

  try {
    // 1. Spelaren öppnar länken och lämnar in sin handling.
    await page.goto(invites[0].path)
    await expect(page.getByRole('heading', { name: invites[0].name })).toBeVisible()
    await expect(page.getByRole('navigation', { name: 'Delar av spelet' })).toBeVisible()
    await expectNoSideScroll(page, 'start')

    await page.getByLabel(/^Handling/).fill('Kommunen öppnar trygghetspunkter i skolan.')
    await page.getByLabel(/^Argument för/).fill('Krisplanen är förberedd sedan i höstas.')
    await page.getByRole('button', { name: 'Lämna in handlingen' }).click()
    await expect(page.getByText('Kommunen öppnar trygghetspunkter i skolan.')).toBeVisible()
    await expectNoSideScroll(page, 'efter inlämning')

    // 2. Kartan på sin flik, och förstorad i en dialog som ryms på skärmen.
    const tabs = page.getByRole('navigation', { name: 'Delar av spelet' })
    await tabs.getByRole('button', { name: 'Karta' }).click()
    await expectNoSideScroll(page, 'kartfliken')
    await page.getByRole('button', { name: 'Förstora' }).click()
    const mapDialog = page.getByRole('dialog', { name: 'Karta' })
    await expect(mapDialog).toBeVisible()
    const box = await mapDialog.boundingBox()
    expect(box.x).toBeGreaterThanOrEqual(0)
    expect(box.x + box.width).toBeLessThanOrEqual(390)
    await mapDialog.getByRole('button', { name: 'Stäng' }).click()
    await expect(mapDialog).toBeHidden()

    // 3. De andra lämnar in och spelledaren avslöjar draget.
    for (const invite of invites.slice(1)) {
      await apiJson(request, 'POST', `/api/scenarios/${run.id}/actions`, {
        code: invite.path.replace('/#/spela/', ''),
        data: {
          actor_id: invite.actor_id,
          description: `${invite.name} agerar i drag 1.`,
          pro_arguments: 'Resurser finns på plats.',
        },
      })
    }
    await apiJson(request, 'POST', `/api/scenarios/${run.id}/reveal-actions`)

    // 4. Spelaren skriver ett motargument mot en annan aktörs handling.
    await tabs.getByRole('button', { name: 'Nu' }).click()
    await expect(page.getByText(`${invites[1].name} agerar i drag 1.`)).toBeVisible()
    await page.getByRole('button', { name: 'Skriv motargument' }).first().click()
    await page.getByLabel(/^Vad talar emot\?/).fill('Skolan saknar reservkraft.')
    await page.getByRole('button', { name: 'Skicka motargument' }).click()
    await expect(page.getByText('Skolan saknar reservkraft.')).toBeVisible()
    await expectNoSideScroll(page, 'efter motargument')

    errors.assertClean()
  } finally {
    await context.close()
  }
})
