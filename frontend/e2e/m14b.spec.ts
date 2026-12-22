import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';

// PL-M14b: a market abroad. From a save that sells cocaine in Europe through Antwerp: choose the
// European market and cap its sales, read the cash waiting there on Shipments, and read the
// Continental Narcotics Office beside the FND. Nothing hidden reaches the page.
test('sell in Europe, see the cash there, and read its own agency', async ({ page }) => {
  test.setTimeout(150_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'europe'], {
    cwd: '../backend',
    stdio: 'ignore',
  });

  // Markets: one at a time; the US Southwest first, then Europe.
  await page.goto('/game/europe/markets');
  const select = page.getByTestId('market-select');
  await expect(select).toBeVisible();
  await expect(page.getByTestId('market-card')).toHaveCount(1);
  await expect(page.getByTestId('market-card')).toContainText('US Southwest');
  await select.getByText('Europe', { exact: true }).click();
  await expect(page.getByTestId('market-card')).toHaveCount(1);
  await expect(page.getByTestId('market-card')).toContainText('Europe');
  await expect(page.getByTestId('market-card')).toContainText('Cocaine');

  // A sales cap set in Europe is Europe's alone.
  await page.getByTestId('market-sell-cap').first().fill('7');
  await page.getByTestId('market-sell-cap-save').first().click();
  await expect(page.getByTestId('markets-error')).toHaveCount(0);
  await page.reload();
  await expect(page.getByTestId('market-sell-cap').first()).not.toHaveValue('7');
  await select.getByText('Europe', { exact: true }).click();
  await expect(page.getByTestId('market-sell-cap').first()).toHaveValue('7');

  // Shipments: the cash waiting in Europe.
  await page.goto('/game/europe/shipments');
  await expect(page.getByText('Waiting in Europe')).toBeVisible();
  await expect(page.getByTestId('shipments-market-cash')).toHaveCount(2);
  await expect(page.getByTestId('shipments-market-cash').last()).toContainText(/\$[1-9]/);

  // The agency: the FND, then the CNO.
  await page.goto('/game/europe/agency');
  await page.getByTestId('agency-select').getByText('Continental Narcotics Office').click();
  await expect(page.getByTestId('agency-name')).toContainText('Continental Narcotics Office');
  await expect(page.getByTestId('agency-budget')).toBeVisible();

  // A month plays, and still nothing hidden is on the page.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2008');
  await expect(page.locator('body')).not.toContainText(/supplied_bp|price_bp|budget_c\b/i);

  // Territory: every name inside the world view, and a European plaza names its own market.
  await page.goto('/game/europe/territory');
  const regions = page.getByTestId('region-select');
  await regions.getByText('World', { exact: true }).click();
  const map = page.getByTestId('world-map');
  const right = (b: { x: number; width: number } | null) => (b ? b.x + b.width : NaN);
  const box = await map.boundingBox();
  const label = await map.locator('text', { hasText: 'Europe' }).boundingBox();
  expect(right(label)).toBeLessThanOrEqual(right(box));
  await regions.getByText('Europe', { exact: true }).click();
  await expect(page.getByTestId('plaza-name')).toHaveText('Algeciras');
  await expect(page.getByText('Europe market').first()).toBeVisible();
});
