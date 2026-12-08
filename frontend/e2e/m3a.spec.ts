import { expect, test } from '@playwright/test';

// PL-M3a: the Territory map goes live. The start plaza is held; make a crew, assign it to a
// neighbouring plaza to start a claim, press Continue, and open Explain for control and tax.
test('territory: holder, a claim, Continue and Explain', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Territory Test Org');
  await page.getByLabel('Leader name').fill('Rosa Paz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('plazas-held')).toHaveText('1 held');

  // A crew of one, from the Organisation screen.
  await page.keyboard.press('5');
  await expect(page.getByRole('heading', { name: 'Organisation' })).toBeVisible();
  await page.getByLabel('Name', { exact: true }).fill('North crew');
  await page.getByTestId('create-submit').click();
  await page.locator('[data-testid="org-box"][data-unit="1"]').click();
  await page.getByTestId('move-member').click();
  await page.getByRole('option').nth(1).click();
  await page.getByTestId('move-submit').click();
  await expect(page.getByTestId('unit-member-row')).toHaveCount(1);

  // The map: the start plaza is ours; the other 23 are unaligned or, from PL-M7a, a rival's.
  await page.keyboard.press('2');
  await expect(page.getByRole('heading', { name: 'Territory map' })).toBeVisible();
  await expect(page.locator('[data-testid="map-plaza"][data-holder="player"]')).toHaveCount(1);
  await expect(page.locator('[data-testid="map-plaza"]')).toHaveCount(24);
  const rivalHeld = await page.locator('[data-testid="map-plaza"][data-holder="rival"]').count();
  expect(rivalHeld).toBeGreaterThan(0);
  await expect(page.locator('[data-testid="map-plaza"][data-holder="unaligned"]')).toHaveCount(
    23 - rivalHeld,
  );
  await page.locator('[data-plaza-key="sierra_sinaloa"]').click();
  await expect(page.getByTestId('plaza-holder')).toHaveText('Yours');
  await expect(page.getByTestId('plaza-home')).toBeVisible();

  // Sierra Madre (Durango) borders the start plaza: assign the crew to start a claim.
  await page.locator('[data-plaza-key="sierra_durango"]').click();
  await expect(page.getByTestId('plaza-holder')).toHaveText('Unaligned');
  await page.getByTestId('plaza-unit-pick').click();
  await page.getByRole('option', { name: 'North crew' }).click();
  await page.getByTestId('plaza-assign').click();
  await expect(page.getByTestId('plaza-holder')).toHaveText('Your claim');
  await expect(page.locator('[data-plaza-key="sierra_durango"]')).toHaveAttribute(
    'data-holder',
    'claim',
  );
  await expect(page.getByTestId('plaza-months-to-held')).toHaveText(/^Held in \d+/);

  // A month passes; the claim's control has moved and Explain adds up its target.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await page.getByTestId('explain-control').click();
  await expect(page.getByTestId('plaza-explain-control')).toBeVisible();
  await expect(page.getByTestId('plaza-explain-total')).not.toBeEmpty();
  await page.keyboard.press('Escape');

  // The home plaza's tax, explained.
  await page.locator('[data-plaza-key="sierra_sinaloa"]').click();
  await expect(page.getByTestId('plaza-yield')).toHaveText(/^\$/);
  await page.getByTestId('explain-yield').click();
  await expect(page.getByTestId('plaza-explain-yield')).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/informant|potential_ability/i);
});
