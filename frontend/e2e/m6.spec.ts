import { expect, test, type Page } from '@playwright/test';

// PL-M6: the council. A new game puts its whole crew on a claim to Sierra Madre (Durango) and
// promotes the cell leader to lieutenant; once the claim is held, the lieutenant is appointed
// its holder from the Territory panel. The Council screen lists them with an Explain on their
// confidence. November's council phase opens the agenda, so it shows while December is played:
// the leader proposes a tribute rate, lobbies the holder and sees the prediction move; playing
// December holds the meeting, and the minutes show in January.

const SEED = 1; // the game's seed: its cell leader stays to December
const MAX_MONTHS = 14; // a claim is held in about 5-12 months; the agenda opens each December

/** Continue one month; return the new date once the header shows it. */
async function next(page: Page): Promise<string> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  // wait on the turn itself (its response), not a fixed time: a month takes longer as the game grows
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  const res = await played;
  expect(res.ok(), `advance: ${res.status()} ${await res.text()}`).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
  return (await page.getByTestId('date').textContent()) ?? '';
}

/** Continue one month on the Council screen, and wait until it shows the new month. */
async function nextOnCouncil(page: Page) {
  const date = await next(page);
  await expect(page.getByTestId('council-date')).toHaveText(date);
}

test('council: appoint a holder, Explain, propose, lobby and read the minutes', async ({
  page,
}) => {
  test.setTimeout(180_000);
  // A fixed seed (PL-M5b fix): on a random one the cell leader deserts before the claim is
  // held on about 4 seeds in 100, on `main` as on PL-M5b, leaving no lieutenant to appoint.
  // Breaking away through the New game screen is m0.spec.ts's.
  const slug = `council-${Date.now() % 1_000_000}`;
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Council Test Org',
      leader_name: 'Marta Ruiz',
      background: 'smuggler',
      seed: SEED,
    },
  });
  expect(made.ok()).toBe(true);
  await page.goto(`/game/${slug}`);
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('council-next-meeting')).toHaveText('Next meeting Dec 2006');

  // The Council screen: no holders, nothing on the agenda.
  await page.getByRole('link', { name: 'Council', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Council' })).toBeVisible();
  await expect(page.getByTestId('council-rate')).toHaveText('20.0%');
  await expect(page.getByTestId('holder-row')).toHaveCount(0);
  await expect(page.getByTestId('agenda-empty')).toBeVisible();

  // A crew of everyone, from the Organisation screen.
  await page.keyboard.press('5');
  await expect(page.getByRole('heading', { name: 'Organisation' })).toBeVisible();
  await page.getByLabel('Name', { exact: true }).fill('North crew');
  await page.getByTestId('create-submit').click();
  await page.locator('[data-testid="org-box"][data-unit="1"]').click();
  const people = page.getByRole('link', { name: 'People', exact: true });
  for (let i = 0; i < 5; i++) {
    await page.getByTestId('move-member').click();
    await page.getByRole('option').nth(i).click();
    await page.getByTestId('move-submit').click();
    await expect(page.getByTestId('unit-member-row')).toHaveCount(i + 1);
  }

  // The crew works a claim on Sierra Madre (Durango).
  await page.keyboard.press('2');
  await page.locator('[data-plaza-key="sierra_durango"]').click();
  await page.getByTestId('plaza-unit-pick').click();
  await page.getByRole('option', { name: 'North crew' }).click();
  await page.getByTestId('plaza-assign').click();
  await expect(page.getByTestId('plaza-holder')).toHaveText('Your claim');

  // Promote the cell leader to lieutenant.
  await people.click();
  await page
    .getByTestId('person-row')
    .filter({ hasText: 'Cell leader' })
    .first()
    .getByTestId('person-link')
    .click();
  const lieutenant = (await page.getByTestId('person-name').textContent()) ?? '';
  await page.getByTestId('promote').click();
  await expect(page.getByTestId('rank')).toContainText('Lieutenant');

  // Continue until the claim is held.
  await page.keyboard.press('2');
  const durango = page.locator('[data-plaza-key="sierra_durango"]');
  for (let i = 0; i < MAX_MONTHS; i++) {
    if ((await durango.getAttribute('data-holder')) === 'player') break;
    const map = page.waitForResponse((r) => r.url().endsWith('/map') && r.ok());
    await next(page);
    await map; // the map shows the new month before it is read again
  }
  await expect(durango).toHaveAttribute('data-holder', 'player');

  // Appoint the lieutenant its holder from the Territory panel.
  await durango.click();
  await expect(page.getByTestId('plaza-holder-name')).toHaveText('Run by the leader directly');
  await page.getByTestId('plaza-holder-pick').click();
  await page.getByRole('option', { name: lieutenant }).click();
  await page.getByTestId('plaza-holder-appoint').click();
  await expect(page.getByTestId('plaza-holder-name')).toContainText(lieutenant);

  // The Council screen lists them; Explain their confidence.
  await page.getByRole('link', { name: 'Council', exact: true }).click();
  await expect(page.getByTestId('holder-row')).toHaveCount(1);
  await expect(page.getByTestId('holder-row').first()).toContainText(lieutenant);
  await page.getByTestId('explain-confidence-' + (await holderId(page))).click();
  await expect(page.getByTestId('council-explain-confidence')).toBeVisible();
  await expect(page.getByTestId('council-explain-total')).toBeVisible();
  await page.keyboard.press('Escape');

  // Continue until the agenda opens (November's council phase: it shows in December).
  for (let i = 0; i < MAX_MONTHS; i++) {
    if ((await page.getByTestId('agenda-empty').count()) === 0) break;
    await nextOnCouncil(page);
  }
  await expect(page.getByTestId('date')).toHaveText(/^Dec \d{4}$/);
  const year = Number(((await page.getByTestId('date').textContent()) ?? '').slice(4));
  await expect(page.getByTestId('motion-1')).toBeVisible();
  await expect(page.getByTestId('motion-status-1')).toHaveText('Open');

  // Propose a lower tribute rule; the prediction is recomputed.
  await page.getByTestId('propose-value-1').click();
  await page.getByRole('option', { name: '15.0%' }).click();
  await page.getByTestId('propose-submit-1').click();
  await expect(page.getByTestId('motion-proposal-1')).toContainText('15.0% tribute');

  // Lobby the holder with a sit-down: the predicted range moves.
  const range = (await page.getByTestId('motion-range-1').textContent()) ?? '';
  const pass = (await page.getByTestId('motion-pass-1').textContent()) ?? '';
  await page.locator('[data-testid^="lobby-sit-1-"]').first().click();
  await expect(page.getByTestId('council-sitdowns')).toHaveText('2');
  await expect
    .poll(async () => [
      await page.getByTestId('motion-range-1').textContent(),
      await page.getByTestId('motion-pass-1').textContent(),
    ])
    .not.toEqual([range, pass]);
  await page.getByTestId('explain-motion-1').click();
  await expect(page.getByTestId('council-explain-motion')).toBeVisible();
  await page.keyboard.press('Escape');

  // Playing December holds the meeting: the minutes show the vote.
  await nextOnCouncil(page);
  await expect(page.getByTestId('date')).toHaveText(`Jan ${year + 1}`);
  await expect(page.getByTestId('motion-minutes-1')).toContainText('for');
  await expect(page.getByTestId('motion-status-1')).toHaveText(/Passed|Failed/);
  await expect(page.locator('body')).not.toContainText(/informant|ambition/i);
});

async function holderId(page: Page): Promise<string> {
  const link = page.getByTestId('holder-row').first().getByRole('link');
  const href = (await link.getAttribute('href')) ?? '';
  return href.split('/').pop() ?? '';
}
