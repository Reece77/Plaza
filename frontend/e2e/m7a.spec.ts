import { expect, test, type Page } from '@playwright/test';

// PL-M7a: rivals. A new game (fixed seed) has five rival organisations: open Rivals and one
// organisation's page, see its plazas on the Territory map (named in the plaza table and the
// legend), continue to January and read a December move in World news and a History row.

const SEED = 3;

/** Continue one month; return the new date once the header shows it. */
async function next(page: Page): Promise<string> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  const res = await played;
  expect(res.ok(), `advance: ${res.status()} ${await res.text()}`).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
  return (await page.getByTestId('date').textContent()) ?? '';
}

test('rivals: the table, a page, the map, World news and History', async ({ page }) => {
  test.setTimeout(180_000);
  const slug = `rivals-${Date.now() % 1_000_000}`;
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Rivals Test Org',
      leader_name: 'Marta Ruiz',
      background: 'smuggler',
      seed: SEED,
    },
  });
  expect(made.ok()).toBe(true);
  await page.goto(`/game/${slug}`);
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');

  // Rivals: five organisations, each with a strength range.
  await page.getByRole('link', { name: 'Rivals', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Rivals' })).toBeVisible();
  await expect(page.getByTestId('rival-row')).toHaveCount(5);
  const link = page.getByTestId('rival-link').first();
  const name = (await link.textContent()) ?? '';
  expect(name).not.toBe('');

  // An organisation's page, reached by keyboard.
  await link.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('rival-name')).toHaveText(name);
  await expect(page.getByTestId('rival-figure').first()).toContainText('leader');
  const plaza = (await page.getByTestId('rival-plaza').first().textContent()) ?? '';
  expect(plaza).not.toBe('');

  // The map names its holder, in the plaza table and the legend.
  await page.getByRole('link', { name: 'Territory map', exact: true }).click();
  await expect(page.getByTestId('legend-rival').filter({ hasText: name })).toHaveCount(1);
  const row = page.getByTestId('plaza-row').filter({ hasText: plaza.replace(' (claimed)', '') });
  await expect(row.first()).toContainText(name);

  // Continue to January: December's moves in World news, December's rows in History.
  for (let i = 0; i < 11; i++) {
    const res = await page.request.post(`/api/saves/${slug}/advance`);
    expect(res.ok()).toBe(true);
  }
  await page.reload();
  await expect(page.getByTestId('date')).toHaveText('Dec 2006');
  await expect(await next(page)).toBe('Jan 2007');
  await page.getByRole('link', { name: 'World news', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'World news' })).toBeVisible();
  await expect(page.getByTestId('news-row').filter({ hasText: 'Dec 2006' }).first()).toBeVisible();
  await page.getByRole('link', { name: 'History', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'History' })).toBeVisible();
  await page.getByRole('tab', { name: 'December' }).click(); // PL-M9d: the Chronicle opens first
  await expect(page.getByTestId('history-row').filter({ hasText: name }).first()).toContainText(
    '2006',
  );
});
