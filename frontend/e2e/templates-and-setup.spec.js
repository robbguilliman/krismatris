import { expect, test } from '@playwright/test'
import { loginAsGm, watchErrors } from './helpers.js'

test('anpassa en färdig mall i 5-stegsguiden och starta eget scenario', async ({ page }) => {
  const guard = watchErrors(page, 'adapt-template')
  await loginAsGm(page)

  // Öppna ett mallkort och klicka "Anpassa som eget scenario".
  await page.getByRole('button', { name: 'Stormen över Västerö', exact: true }).click()
  await page.getByRole('button', { name: 'Anpassa som eget scenario' }).click()

  await expect(page).toHaveURL(/#\/nytt\/1$/)
  const titleInput = page.getByLabel('Titel')
  await expect(titleInput).toHaveValue(/Stormen över Västerö \(egen\)/)

  // Byt titel till egen kontext och gå vidare till sista steget.
  await titleInput.fill('Egen kommunövning 2026')
  await page.getByRole('button', { name: /Nästa/ }).click()
  await expect(page).toHaveURL(/#\/nytt\/2$/)
  await page.getByRole('button', { name: /Nästa/ }).click()
  await expect(page).toHaveURL(/#\/nytt\/3$/)
  await expect(page.getByLabel('Namn').first()).toHaveValue('Västerö kommun')
  await page.getByRole('button', { name: /Nästa/ }).click()
  await expect(page).toHaveURL(/#\/nytt\/4$/)
  await page.getByRole('button', { name: /Nästa/ }).click()
  await expect(page).toHaveURL(/#\/nytt\/5$/)

  // Starta spelet från det anpassade utkastet.
  await page.getByRole('button', { name: 'Starta spelet' }).click()
  await expect(page).toHaveURL(/#\/scenarios\/\d+$/)
  await expect(page.getByText('Egen kommunövning 2026').first()).toBeVisible()

  guard.assertClean()
})
