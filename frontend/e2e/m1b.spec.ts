import { expect, test } from '@playwright/test';

// PL-M1b: recruit a member end to end. Open a search with a sponsor, press Continue, meet a
// recruit, make an offer, press Continue, and find the new member on People with pay and a
// sponsor. Then set a pay policy and promote a member.
test('recruit a member, set the pay policy, promote', async ({ page }) => {
  // A fixed seed: on about 1 seed in 130 the recruit accepts and deserts in the same month, so
  // People, which lists active members, rightly leaves them out (PL-M20a).
  await page.route('**/api/saves', async (route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    const body = route.request().postDataJSON() as Record<string, unknown>;
    return route.continue({ postData: JSON.stringify({ ...body, seed: 1 }) });
  });
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Recruit Test Org');
  await page.getByLabel('Leader name').fill('Rita Leader');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('payroll')).not.toHaveText('$0.00');

  // The fourth screen in the navigation, by its number key.
  await page.keyboard.press('4');
  await expect(page.getByRole('heading', { name: 'Recruitment' })).toBeVisible();
  await expect(page.getByTestId('region-row')).toHaveCount(3);
  await page.getByRole('combobox', { name: 'Sponsor' }).click();
  await page.getByRole('option').first().click();
  await page.getByTestId('open-search').click();
  await expect(page.getByTestId('pool-row')).toHaveCount(1);

  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await expect(page.getByTestId('recruit-row').first()).toBeVisible();
  await page.getByTestId('recruit-link').first().click();
  await expect(page.getByTestId('recruit-panel')).toBeVisible();
  const name = ((await page.getByTestId('recruit-name').textContent()) ?? '').trim();
  await page.getByTestId('meet').click();
  await expect(page.getByTestId('offer-hint')).toContainText('Likely response');
  const amount = page.getByLabel('Offer a month ($)');
  const ask = Number(await amount.inputValue());
  await amount.fill(String(ask * 2));
  await expect(page.getByTestId('offer-hint')).toContainText('likely');
  await page.getByTestId('make-offer').click();
  await expect(page.getByTestId('offer-status').first()).toHaveText('pending');
  await expect(page.locator('body')).not.toContainText(/informant/i);

  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Mar 2006');
  await expect(page.getByTestId('offer-status').first()).toHaveText('accepted');
  await expect(page.getByTestId('recent-line').first()).toBeVisible();

  await page.getByRole('link', { name: 'People', exact: true }).click();
  // The recruit is a member now (a crew member may also have deserted, so count by name).
  await expect(page.getByRole('link', { name, exact: true })).toBeVisible();
  await expect(page.getByTestId('morale-band').first()).toBeVisible();

  // The pay policy: lag at 80% of the market.
  await page.getByRole('link', { name: 'Recruitment', exact: true }).click();
  await page.getByText('lag', { exact: true }).click();
  await page.getByLabel('Share of market (%)').fill('80');
  await page.getByTestId('set-pay-policy').click();
  await expect(page.getByTestId('pay-policy')).toContainText('lag (80%');

  // Promote an associate (the starting lookout or the new recruit), chosen by rank: crew may
  // desert, so not by position.
  await page.getByRole('link', { name: 'People', exact: true }).click();
  await page
    .getByTestId('person-row')
    .filter({ hasText: 'Associate' })
    .last()
    .getByTestId('person-link')
    .click();
  const before = await page.getByTestId('pay').textContent();
  await page.getByTestId('promote').click();
  await expect(page.getByTestId('rank')).toContainText('Member');
  await expect(page.getByTestId('pay')).not.toHaveText(before ?? '');
  await expect(page.locator('body')).not.toContainText(/informant/i);
});
