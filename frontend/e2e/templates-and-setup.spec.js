import { expect, test } from '@playwright/test'
import { apiJson, loginAsGm, watchErrors } from './helpers.js'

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

test('redigera en egen mall: oförändrad sparning och en ändrad aktör', async ({ page, request }) => {
  const guard = watchErrors(page, 'edit-template')
  const original = await apiJson(request, 'GET', '/api/templates/vastero/package')
  const title = 'Egen mall att redigera'
  const { key } = await apiJson(request, 'POST', '/api/scenarios/import', {
    data: { ...original, title },
  })
  const saved = await apiJson(request, 'GET', `/api/templates/${key}/package`)
  await loginAsGm(page)

  async function openForEditing() {
    await page.goto('/#/')
    await page.getByRole('button', { name: title, exact: true }).click()
    await page.getByRole('button', { name: 'Redigera', exact: true }).click()
    await expect(page).toHaveURL(/#\/nytt\/1$/)
    await expect(page.getByRole('heading', { name: 'Redigera mall' })).toBeVisible()
    await expect(page.getByLabel('Titel')).toHaveValue(title) // ingen "(kopia)"
  }

  async function saveFromLastStep() {
    await page.goto('/#/nytt/5') // alla steg är klara, så sista steget öppnas direkt
    await expect(page.getByRole('heading', { name: 'Granska och starta' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Starta spelet' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Spara ändringarna' }).click()
    await expect(page.getByText('Ändringarna i mallen')).toBeVisible()
  }

  // Öppnad och sparad utan ändringar: mallen är exakt likadan.
  await openForEditing()
  await saveFromLastStep()
  expect(await apiJson(request, 'GET', `/api/templates/${key}/package`)).toEqual(saved)

  // En ändrad aktör sparas i samma mall, med samma nyckel.
  await openForEditing()
  await page.goto('/#/nytt/3')
  await page.getByLabel('Namn').first().fill('Kommunen')
  await saveFromLastStep()
  const changed = await apiJson(request, 'GET', `/api/templates/${key}/package`)
  expect(changed.actors[0].name).toBe('Kommunen')
  expect(changed.tokens.map(({ x, y }) => [x, y])).toEqual(saved.tokens.map(({ x, y }) => [x, y]))

  guard.assertClean()
})
