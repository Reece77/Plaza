import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';

// PL-M14a: the world view and entering a region. From a save that holds Mazatlán: read the
// Pacific corridor as an estimate in the world view, by keyboard; open its map; send the crew to
// Manzanillo, which enters the region; and see its plazas and organisations appear. No true
// flow figure reaches the page.
test('the world view, and a first crew enters a region', async ({ page }) => {
  test.setTimeout(120_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'coast'], {
    cwd: '../backend',
    stdio: 'ignore',
  });
  await page.goto('/game/coast/territory');
  await expect(page.getByRole('heading', { name: 'Territory map' })).toBeVisible();
  await expect(page.locator('[data-testid="map-plaza"]')).toHaveCount(24);

  // The world view: seven regions (four until PL-M14b), by keyboard.
  await page.getByTestId('region-select').getByText('World', { exact: true }).click();
  await expect(page.getByTestId('world-region')).toHaveCount(7);
  await page.getByTestId('world-map').focus();
  await page.keyboard.press('Home');
  await expect(page.getByTestId('region-status')).toHaveText('Present');
  await page.locator('[data-region-key="pacific"]').click();
  await expect(page.getByTestId('region-name')).toHaveText('Pacific corridor');
  await expect(page.getByTestId('region-status')).toHaveText('Not entered');
  await expect(page.getByTestId('region-traffic')).toContainText('estimate');
  await expect(page.getByTestId('region-holder').first()).toContainText(/about \d+–\d+%/);

  // Its map, still an estimate: no organisation is named on a plaza.
  await page.getByTestId('world-map').focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('[data-testid="map-plaza"]')).toHaveCount(6);
  await page.locator('[data-plaza-key="manzanillo"]').click();
  await expect(page.getByTestId('plaza-holder')).toContainText('organisations');

  // The first crew sent there enters the region and opens a war on whoever holds the port.
  await page.getByTestId('plaza-unit-pick').click();
  await page.getByRole('option', { name: 'Coast crew' }).click();
  await page.getByTestId('plaza-assign').click();
  await expect(page.locator('[data-plaza-key="manzanillo"]')).toHaveAttribute(
    'data-holder',
    'rival',
  );
  await expect(page.getByTestId('plaza-war-link')).toBeVisible();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006'); // Enter above played no month

  // Back in the world view it is entered, with exact shares and a war.
  await page.getByTestId('region-select').getByText('World', { exact: true }).click();
  await page.locator('[data-region-key="pacific"]').click();
  await expect(page.getByTestId('region-status')).toHaveText('Present');
  await expect(page.getByTestId('region-traffic')).toHaveCount(0);
  await expect(page.getByTestId('region-holder').first()).not.toContainText('about');
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await expect(page.locator('body')).not.toContainText(/traffic_bp|share_bp/i);
});
