import { expect, test } from '@playwright/test';

// PL-M2: the Organisation screen. Make a crew, move a member into it and give it a leader,
// appoint a second-in-command with authority, press Continue and see the structure again.
test('organisation: cells diagram, units and seats', async ({ page }) => {
  // New game draws a random seed; on about 1 in 75 the delegate finds no one to look for in the
  // first month, so the last line below had nothing to read. The spec plays seed 1.
  await page.route('**/api/saves', async (route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    const body = route.request().postDataJSON() as Record<string, unknown>;
    return route.continue({ postData: JSON.stringify({ ...body, seed: 1 }) });
  });
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Structure Test Org');
  await page.getByLabel('Leader name').fill('Lena Ortiz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('coordination')).toHaveText(/%$/);

  // The fifth screen in the navigation (after PL-M1b's Recruitment), by its number key.
  await page.keyboard.press('5');
  await expect(page.getByRole('heading', { name: 'Organisation' })).toBeVisible();
  await expect(page.getByTestId('org-summary')).toContainText('9 members');
  await expect(page.getByTestId('org-box')).toHaveCount(1);
  await expect(page.getByTestId('cells-locked')).toContainText('20 members');
  await expect(page.getByTestId('unit-member-row')).toHaveCount(8);

  // A crew, with a member moved into it.
  await page.getByLabel('Name', { exact: true }).fill('North crew');
  await page.getByTestId('create-submit').click();
  await expect(page.getByTestId('org-box')).toHaveCount(2);
  await page.locator('[data-testid="org-box"][data-unit="1"]').click();
  await expect(page.getByTestId('unit-panel-title')).toHaveText('Crew: North crew');
  await page.getByTestId('move-member').click();
  await page.getByRole('option').nth(1).click();
  await page.getByTestId('move-submit').click();
  await expect(page.getByTestId('unit-member-row')).toHaveCount(1);

  // Its only member leads it (the second crew member is a cell leader, so may lead a crew).
  await page.getByTestId('leader-select').click();
  await page.getByRole('option').first().click();
  await page.getByRole('button', { name: 'Set leader' }).click();
  await expect(page.locator('[data-testid="org-box"][data-unit="1"]')).not.toContainText(
    'no leader',
  );

  // The crew's leader runs a recruitment plan for couriers (delegated recruitment).
  await page.getByTestId('plan-owner').click();
  await page.getByRole('option').first().click();
  await page.getByTestId('plan-role').click();
  await page.getByRole('option', { name: 'Courier and driver' }).click();
  await page.getByTestId('plan-submit').click();
  await expect(page.getByTestId('plan-row')).toHaveCount(1);

  // A second-in-command with authority.
  const seat = page.getByTestId('seat-second_in_command');
  await expect(seat.getByTestId('seat-holder')).toHaveText('Vacant');
  await page.getByTestId('appoint-second_in_command').click();
  await page.getByRole('option').first().click();
  await seat.getByRole('button', { name: 'Appoint' }).click();
  await expect(seat.getByTestId('seat-holder')).not.toHaveText('Vacant');
  await expect(seat.getByTestId('seat-fit')).toHaveText(/weak|fair|good|strong/);
  await seat.getByTestId('authority-second_in_command').check();
  // Wait for the save itself: the switch shows checked before the server has answered.
  const saved = page.waitForResponse(
    (r) => r.url().endsWith('/actions') && r.request().method() === 'POST',
  );
  await seat.getByTestId('authority-save-second_in_command').click();
  expect((await saved).ok()).toBe(true);
  await expect(seat.getByTestId('authority-second_in_command')).toBeChecked();
  await expect(page.locator('body')).not.toContainText(/informant|mistake/i);

  // A month passes and the structure is still there.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await page.getByRole('link', { name: 'Organisation' }).click();
  await expect(page.getByTestId('org-box')).toHaveCount(2);
  await expect(page.getByTestId('plan-row')).toContainText('last month opened a new search');
});
