import { expect, test } from '@playwright/test'
import { apiJson, loginAsGm, watchErrors } from './helpers.js'

test('fullt flöde med spelledare, spelare, lagmedlem (läsvy), sekreterare, projektor och rapport', async ({
  browser,
  request,
}) => {
  const gmContext = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const playerContext = await browser.newContext({ viewport: { width: 1280, height: 860 } })
  const viewerContext = await browser.newContext({ viewport: { width: 1280, height: 860 } })
  const scribeContext = await browser.newContext({ viewport: { width: 1280, height: 860 } })
  const projectorContext = await browser.newContext({ viewport: { width: 1440, height: 900 } })

  const gmPage = await gmContext.newPage()
  const playerPage = await playerContext.newPage()
  const viewerPage = await viewerContext.newPage()
  const scribePage = await scribeContext.newPage()
  const projectorPage = await projectorContext.newPage()

  const guards = [
    watchErrors(gmPage, 'gm'),
    watchErrors(playerPage, 'player'),
    watchErrors(viewerPage, 'viewer'),
    watchErrors(scribePage, 'scribe'),
    watchErrors(projectorPage, 'projector'),
  ]

  try {
    // 1. Spelledaren loggar in och startar Stormen över Västerö i fullt läge.
    await loginAsGm(gmPage)
    await gmPage.getByRole('button', { name: 'Stormen över Västerö', exact: true }).click()
    await gmPage.getByRole('button', { name: /Spela fullt läge/ }).click()
    await expect(gmPage).toHaveURL(/#\/scenarios\/\d+$/)
    const scenarioId = Number(gmPage.url().match(/#\/scenarios\/(\d+)$/)[1])

    // Hämta inbjudningslänkar och sekreterarlänk via dialogen Bjud in spelare.
    await gmPage.getByRole('button', { name: 'Bjud in spelare' }).click()
    const inviteDialog = gmPage.getByRole('dialog', { name: 'Bjud in spelare' })
    await expect(inviteDialog).toBeVisible()
    await expect(inviteDialog.getByText('Flera i laget? Visa läslänk').first()).toBeVisible()
    await expect(inviteDialog.getByText('Sekreterare (valfritt)')).toBeVisible()
    await inviteDialog.getByRole('button', { name: 'Stäng' }).click()

    const invites = await apiJson(request, 'GET', `/api/scenarios/${scenarioId}/invites`)
    const scribeInvite = await apiJson(request, 'GET', `/api/scenarios/${scenarioId}/scribe-invite`)
    expect(invites.length).toBe(4)
    expect(invites[0].view_path).toMatch(/^\/#\/lag\//)
    expect(scribeInvite.path).toMatch(/^\/#\/sekreterare\//)

    // 2. Öppna Spelare 1, Lagmedlem 1 (#/lag), Sekreterare (#/sekreterare) och Projektor.
    await playerPage.goto(invites[0].path)
    await expect(playerPage).toHaveURL(/#\/spela$/)
    await expect(playerPage.getByRole('heading', { name: invites[0].name })).toBeVisible()

    await viewerPage.goto(invites[0].view_path)
    await expect(viewerPage).toHaveURL(/#\/lag$/)
    await expect(viewerPage.getByText(/Lagmedlem \(läsvy\)/)).toBeVisible()
    await expect(viewerPage.getByRole('heading', { name: invites[0].name })).toBeVisible()
    await expect(
      viewerPage.getByText('Väntar på att lagets skrivare lämnar in er handling.'),
    ).toBeVisible()
    // 100 % ren läsvy: inga formulär eller skrivknappar.
    await expect(viewerPage.locator('form')).toHaveCount(0)
    await expect(viewerPage.locator('textarea')).toHaveCount(0)

    await scribePage.goto(scribeInvite.path)
    await expect(scribePage).toHaveURL(/#\/sekreterare$/)
    await expect(scribePage.getByText(/SEKRETERARE · DRAG 1/)).toBeVisible()
    await expect(scribePage.getByRole('button', { name: 'Egna skärmar' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    // Sekreteraren kan förstora kartan och rita på den.
    await scribePage.getByRole('button', { name: 'Förstora' }).click()
    await expect(scribePage.getByRole('button', { name: 'Förminska' })).toBeVisible()
    await scribePage.getByRole('button', { name: 'Rita' }).click()
    await expect(scribePage.getByRole('group', { name: 'Ritverktyg' })).toBeVisible()
    await scribePage.getByRole('button', { name: 'Klar' }).click()
    await scribePage.getByRole('button', { name: 'Förminska' }).click()

    await projectorPage.goto(`/#/scenarios/${scenarioId}/projektor`)
    await expect(projectorPage.getByText(/DRAG 1/)).toBeVisible()

    // 3. Spelledaren går till Handlingar — Egna skärmar är förvalt (inget tomt formulär visas).
    await gmPage.getByRole('button', { name: 'Till handlingarna' }).click()
    await expect(gmPage.getByRole('heading', { name: 'Handlingar från spelarna' })).toBeVisible()
    await expect(gmPage.getByRole('button', { name: 'Egna skärmar' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    await expect(
      gmPage
        .locator('[data-actor-panel]:not([hidden])')
        .getByText('Väntar på inlämning från aktörens skärm.'),
    ).toBeVisible()

    // 4. Spelare 1 lämnar in sin handling. Lagmedlemmen ser den live, men projektorn döljer den.
    await playerPage.getByLabel(/^Handling/).fill('Kommunen öppnar trygghetspunkter i skolan.')
    await playerPage.getByLabel(/^Önskat resultat/).fill('Invånarna har värme och information.')
    await playerPage.getByLabel(/^Argument för/).fill('Krisplanen är förberedd sedan i höstas.')
    await playerPage.getByRole('button', { name: 'Lämna in handlingen' }).click()
    await expect(
      playerPage.getByText('Kommunen öppnar trygghetspunkter i skolan.'),
    ).toBeVisible()

    await expect(
      viewerPage.getByText('Kommunen öppnar trygghetspunkter i skolan.'),
    ).toBeVisible()
    await expect(viewerPage.getByRole('button', { name: 'Ändra handlingen' })).toHaveCount(0)
    await expect(
      projectorPage.getByText('Kommunen öppnar trygghetspunkter i skolan.'),
    ).toHaveCount(0)

    // Övriga 3 aktörer lämnar in via sina respektive spelarkoder.
    for (const invite of invites.slice(1)) {
      const code = invite.path.replace('/#/spela/', '')
      await apiJson(request, 'POST', `/api/scenarios/${scenarioId}/actions`, {
        code,
        data: {
          actor_id: invite.actor_id,
          description: `${invite.name} agerar i drag 1.`,
          desired_result: 'Stabiliserar läget.',
          pro_arguments: 'Resurser finns på plats.',
        },
      })
    }

    // 5. Spelledaren ser att alla 4 är klara och avslöjar handlingarna (dubbelbekräftelse).
    await expect(gmPage.getByText('Alla är klara.')).toBeVisible()
    await gmPage.getByRole('button', { name: 'Visa handlingarna för alla' }).click()
    await gmPage.getByRole('button', { name: 'Bekräfta: Visa handlingarna för alla' }).click()
    await expect(gmPage.getByRole('heading', { name: 'Vad talar emot?' })).toBeVisible()

    // Projektorn och lagmedlemmen ser nu alla handlingar.
    await expect(
      projectorPage.getByText('Kommunen öppnar trygghetspunkter i skolan.'),
    ).toBeVisible()
    await expect(viewerPage.getByText(`${invites[1].name} agerar i drag 1.`)).toBeVisible()
    await expect(viewerPage.getByRole('button', { name: 'Skriv motargument' })).toHaveCount(0)

    // Spelare 1 skickar ett motargument mot aktör 2.
    await playerPage.getByRole('button', { name: 'Skriv motargument' }).first().click()
    await playerPage.getByLabel(/Vad talar emot/).fill('Vägarna är ännu inte röjda.')
    await playerPage.getByRole('button', { name: 'Skicka motargument' }).click()
    await expect(playerPage.getByText('Vägarna är ännu inte röjda.')).toBeVisible()

    // 6. Sekreteraren lägger till ett faktum (och har inga avgör-knappar).
    await scribePage.getByRole('button', { name: 'Fakta, mätare & logg' }).click()
    await scribePage.getByRole('button', { name: 'Lägg till faktum' }).click()
    await scribePage.getByLabel('Vad är sant nu?').fill('Skolan har reservkraft i 48 timmar.')
    await scribePage.getByRole('button', { name: 'Spara faktum' }).click()
    await expect(scribePage.getByText('Skolan har reservkraft i 48 timmar.')).toBeVisible()
    await expect(scribePage.getByRole('button', { name: /Slå tärning/ })).toHaveCount(0)

    // 7. Spelledaren avgör handlingarna via API för stabila tärningsutfall och går vidare i UI.
    const scenarioNow = await apiJson(request, 'GET', `/api/scenarios/${scenarioId}`)
    for (const action of scenarioNow.actions) {
      await apiJson(request, 'POST', `/api/actions/${action.id}/adjudicate`, {
        data: { strong_pro: 1, strong_counter: 0, own_roll: 8 },
      })
      await apiJson(request, 'PUT', `/api/actions/${action.id}`, {
        data: { narrative: `Utfall sparat för handling ${action.id}.` },
      })
    }

    // Sekreteraren flyttar en markör från ett handlingskort. Flytten hör till handlingen i loggen.
    await scribePage.getByRole('button', { name: 'Draget & karta' }).click()
    await scribePage.getByRole('button', { name: 'Flytta markör' }).first().click()
    const pickToken = scribePage.getByText('Vilken markör ska flyttas?')
    if (await pickToken.isVisible()) {
      await pickToken.locator('..').getByRole('button').first().click()
    }
    await expect(scribePage.getByRole('button', { name: 'Avbryt flytten' })).toBeVisible()
    await scribePage.locator('[class*="@container"]').first().click({ position: { x: 12, y: 12 } })
    await expect(scribePage.getByRole('button', { name: 'Avbryt flytten' })).toHaveCount(0)
    const afterMove = await apiJson(request, 'GET', `/api/scenarios/${scenarioId}`)
    expect(afterMove.moves.length).toBeGreaterThan(0)
    expect(afterMove.moves.at(-1).action_id).not.toBeNull()

    // Spelledaren går till Klart och avslutar spelet.
    await expect(gmPage.getByText('Alla handlingar är avgjorda.')).toBeVisible()
    await gmPage.getByRole('button', { name: 'Sammanfatta draget' }).click()
    await expect(gmPage.getByRole('heading', { name: 'Det här hände i draget' })).toBeVisible()
    await gmPage.getByRole('button', { name: 'Avsluta spelet' }).last().click()
    const finishDialog = gmPage.getByRole('dialog', { name: 'Avsluta spelet' })
    await finishDialog.getByRole('button', { name: 'Ja, avsluta spelet' }).click()
    await expect(gmPage).toHaveURL(new RegExp(`#/scenarios/${scenarioId}/report$`))

    // 8. Spelare 1 lämnar reflektionssvar; lagmedlemmen ser lugn text utan formulär.
    await expect(playerPage.getByLabel('Vad ville ni uppnå?')).toBeVisible()
    await playerPage.getByLabel('Vad ville ni uppnå?').fill('Hålla kommunen trygg.')
    await playerPage.getByRole('button', { name: 'Lämna svaren' }).click()
    await expect(playerPage.getByText('Svaren är sparade.')).toBeVisible()
    await expect(
      viewerPage.getByText(
        'Omgången är avslutad. Prata ihop er i laget – er skrivare lämnar lagets gemensamma svar.',
      ),
    ).toBeVisible()

    // 9. Spelledaren avslöjar dolda mål och öppnar presentationen (bildspel).
    await gmPage.getByRole('button', { name: 'Avslöja dolda mål' }).click()
    await gmPage.getByRole('button', { name: 'Ja, avslöja för alla' }).click()
    await expect(gmPage.getByText('Målen är avslöjade.')).toBeVisible()

    await gmPage.goto(`/#/scenarios/${scenarioId}/presentation/data,players`)
    await expect(gmPage.getByRole('button', { name: 'Nästa' })).toBeVisible()
    await gmPage.getByRole('button', { name: 'Nästa' }).click()

    for (const guard of guards) guard.assertClean()
  } finally {
    await Promise.all([
      gmContext.close(),
      playerContext.close(),
      viewerContext.close(),
      scribeContext.close(),
      projectorContext.close(),
    ])
  }
})
