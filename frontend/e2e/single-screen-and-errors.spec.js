import { expect, test } from '@playwright/test'
import { loginAsGm, watchErrors } from './helpers.js'

test('en-skärmsspel i grundläge behåller inmatningsläge över omladdning', async ({ page }) => {
  const guard = watchErrors(page, 'single-screen')
  await loginAsGm(page)

  await page.getByRole('button', { name: 'Stormen över Västerö', exact: true }).click()
  await page.getByRole('button', { name: /Spela grundläge/ }).click()
  await expect(page).toHaveURL(/#\/scenarios\/\d+$/)

  await page.getByRole('button', { name: 'Till handlingarna' }).click()
  await expect(page.getByRole('button', { name: 'Egna skärmar' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )

  // Byt till Skriv på denna skärm — formuläret öppnas direkt.
  const activePanel = page.locator('[data-actor-panel]:not([hidden])')
  await page.getByRole('button', { name: 'Skriv på denna skärm' }).click()
  await expect(page.getByRole('heading', { name: 'Vad gör aktören?' })).toBeVisible()
  await expect(activePanel.getByLabel(/^Handling/)).toBeVisible()

  // Ladda om sidan och bekräfta att valet ligger kvar.
  await page.reload()
  await page.getByRole('button', { name: 'Till handlingarna' }).click()
  await expect(page.getByRole('button', { name: 'Skriv på denna skärm' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await expect(activePanel.getByLabel(/^Handling/)).toBeVisible()

  // Lämna in första aktörens handling på samma skärm — hoppar automatiskt vidare till aktör 2.
  await activePanel.getByLabel(/^Handling/).fill('Kommunen säkrar reservkraft till äldreboendet.')
  await activePanel.getByLabel(/^Argument för/).fill('Elverk finns i förrådet.')
  await page.getByRole('button', { name: 'Spara handling' }).click()
  await expect(page.getByText('Skriv handlingen för Kraftbolaget.')).toBeVisible()

  guard.assertClean()
})

test('ogiltiga spelarkoder och läskoder visar tydligt fel utan krasch', async ({ browser }) => {
  const context = await browser.newContext()
  const page = await context.newPage()
  // 401 i nätverksanrop loggas av Chromium som console.error, så kontrollera bara ohanterade sidfel.
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  try {
    await page.goto('/#/spela/ogiltig-kod-123')
    await expect(page.getByText('Länken gäller inte. Be spelledaren om en ny.')).toBeVisible()

    await page.goto('/#/lag/ogiltig-kod-456')
    await expect(page.getByText('Länken gäller inte. Be spelledaren om en ny.')).toBeVisible()

    expect(pageErrors).toEqual([])
  } finally {
    await context.close()
  }
})
