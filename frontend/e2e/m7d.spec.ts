import { expect, test, type Page } from '@playwright/test';

// PL-M7d: cut and quality. On the Markets screen a heavy cut is set for cannabis; the next
// months sell more lots at a lower tier; the reputation band falls and both Explains open;
// the page carries bands, never an exact reputation or harm value.
async function next(page: Page, label: string) {
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText(label);
}

test('cut and quality: a heavy cut, reputation and harm bands with Explain', async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Cut Test Org');
  await page.getByLabel('Leader name').fill('Ana Ruiz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await next(page, 'Feb 2006');
  await next(page, 'Mar 2006');

  await page.keyboard.press('8');
  await expect(page.getByRole('heading', { name: 'Markets' })).toBeVisible();
  const cannabis = page.getByTestId('market-row').first();
  await expect(cannabis.getByTestId('market-cut-level')).toHaveText('None');
  await expect(page.getByTestId('market-reputation-cannabis')).toHaveText(
    /^(poor|weak|fair|good|strong) \((rising|steady|falling)\)/,
  );
  await expect(page.getByTestId('market-harm-band')).toHaveText('low');

  // A heavy cut, from the next month's sales.
  await page.getByTestId('market-cut').getByText('Heavy').click();
  await expect(cannabis.getByTestId('market-cut-level')).toHaveText('Heavy');
  for (const label of ['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']) {
    await next(page, `${label} 2006`);
  }
  await expect(page.getByTestId('market-reputation-cannabis')).toContainText('(falling)');

  // The margin's Explain names the cut's outcomes; reputation's and harm's Explain open.
  await page.getByTestId('explain-margin-cannabis').click();
  await expect(page.getByTestId('supply-explain-margin')).toContainText(
    'Extra lots sold from the cut',
  );
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-reputation-cannabis').click();
  await expect(page.getByTestId('reputation-explain')).toContainText('Price from reputation');
  await expect(page.getByTestId('reputation-explain')).toContainText('heavy');
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-harm').click();
  await expect(page.getByTestId('harm-explain-band')).toContainText('Harm low');
  await expect(page.getByTestId('harm-explain-outcomes')).toContainText('Press attention');
  await page.keyboard.press('Escape');

  // No exact reputation or harm value: each is shown only as a band word.
  const rep = await page.getByTestId('market-reputation-cannabis').innerText();
  expect(rep).not.toMatch(/\d/);
  const harm = await page.getByTestId('market-harm-band').innerText();
  expect(harm).not.toMatch(/\d/);
});
