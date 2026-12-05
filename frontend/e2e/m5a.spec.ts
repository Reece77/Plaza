import { expect, test, type Page } from '@playwright/test';

// PL-M5a: heat. A new game has no heat until its first month is played; then the Heat screen
// shows the organisation's band and trend, the press, and people, sites and routes by band, with
// Explain on the organisation and on a site (shares in 5% steps). Heat shows on the Overview,
// the Territory map (its heat view and the plaza panel) and a Person, and never as a number.

const BANDS = /^(Low|Raised|High|Severe|Extreme)$/;

async function next(page: Page): Promise<void> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  // wait on the turn itself (its response), not a fixed time: a month takes longer as the game grows
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  const res = await played;
  expect(res.ok(), `advance: ${res.status()} ${await res.text()}`).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
}

test('heat: bands, Explain, a trend that moves, and no exact value', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill(`Heat Test Org ${Date.now() % 1_000_000}`);
  await page.getByLabel('Leader name').fill('Marta Ruiz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');

  // Before the first month: the organisation is low, and no site has heat yet.
  await page.getByRole('link', { name: 'Heat', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Heat', exact: true })).toBeVisible();
  await expect(page.getByTestId('heat-org-band')).toHaveText('Low');
  await expect(page.getByTestId('heat-site-row')).toHaveCount(0);

  // A month played: the start site and route have heat, with a band and a trend. A first
  // month's gain may be under the steady line, so its trend can read steady (the seed is random).
  await next(page);
  await expect(page.getByTestId('heat-site-row')).toHaveCount(1);
  const site = page.getByTestId('heat-site-row').first();
  await expect(site.getByTestId('heat-band')).toHaveText(BANDS);
  await expect(site).toContainText(/rising|steady/);
  await expect(page.getByTestId('heat-route-row').first()).toContainText(/rising|steady/);
  await expect(page.getByTestId('heat-person-row').first().getByTestId('heat-band')).toHaveText(
    BANDS,
  );

  // Explain on the organisation, then on the site: a band and shares in 5% steps.
  await page.getByTestId('heat-explain-organisation').click();
  await expect(page.getByTestId('heat-explain')).toBeVisible();
  await expect(page.getByTestId('heat-explain-band')).toHaveText(BANDS);
  await expect(page.getByTestId('heat-explain-share').first()).toHaveText(/\d+%$/);
  for (const share of await page.getByTestId('heat-explain-share').allTextContents()) {
    expect(Number(/(\d+)%$/.exec(share)?.[1]) % 5).toBe(0);
  }
  await page.keyboard.press('Escape');
  await site.getByTestId('heat-explain-site').click();
  await expect(page.getByTestId('heat-explain-share').first()).toBeVisible();
  await page.keyboard.press('Escape');

  // Two months on, the route's heat is rising over the year (on every one of seeds 1-200 in
  // the pure sim; it leaves low in about a year and a half).
  for (let i = 0; i < 2; i++) await next(page);
  await expect(page.getByTestId('heat-route-row').first()).toContainText('rising');

  // No number on the Heat screen itself, once the names are set aside (a route may be named
  // after its highway): bands and trends only.
  const screen = page.getByTestId('heat-screen');
  let text = await screen.innerText();
  for (const name of await screen.locator('tbody tr td:first-child').allInnerTexts()) {
    text = text.replace(name, '');
  }
  expect(text).not.toMatch(/\d/);

  // The Overview's Heat card.
  await page.getByRole('link', { name: 'Overview', exact: true }).click();
  await expect(page.getByTestId('overview-heat-band')).toHaveText(BANDS);
  await expect(page.getByTestId('overview-press-band')).toContainText('Press attention');

  // The Territory map: the heat view shades the home plaza, and its panel shows the band.
  await page.getByRole('link', { name: 'Territory map', exact: true }).click();
  await page.getByTestId('map-view-toggle').getByText('Heat').click();
  const home = page.locator('[data-testid="map-plaza"][data-holder="player"]').first();
  await expect(home).not.toHaveAttribute('data-heat-band', 'none');
  await home.click();
  await expect(page.getByTestId('plaza-heat-band')).toHaveText(BANDS);
  await page.getByTestId('explain-plaza-heat').click();
  await expect(page.getByTestId('heat-explain')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByTestId('route-heat-band')).toHaveText(BANDS);

  // A Person: band, trend and Explain.
  await page.getByRole('link', { name: 'People', exact: true }).click();
  await page.getByTestId('person-link').first().click();
  await expect(page.getByTestId('person-heat-band')).toHaveText(BANDS);
  await page.getByTestId('person-heat-explain').click();
  await expect(page.getByTestId('heat-explain-share').first()).toBeVisible();
});
