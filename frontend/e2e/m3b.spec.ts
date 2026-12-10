import { expect, test } from '@playwright/test';

// PL-M3b: products and supply. A new game starts with a cannabis field in the home plaza;
// the Supply chain shows the requires-graph; a second field is opened and crewed; Continue
// works it and sells its lots; the
// Sites screen explains output and quality, the Markets screen the margin; a sell cap is set.
test('supply: the chain, a site, Continue, Explain and a sell cap', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Supply Test Org');
  await page.getByLabel('Leader name').fill('Rosa Paz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('production-lots')).toContainText('1 site');

  // The Supply chain: products, families and inputs, linked by requires and accepts.
  await page.keyboard.press('6');
  await expect(page.getByRole('heading', { name: 'Supply chain' })).toBeVisible();
  await expect(page.getByTestId('chain-node')).toHaveCount(22); // PL-M7c: heroin, its family and plant input; cocaine and its import node
  await page.locator('[data-testid="chain-node"][data-key="ephedrine"]').click();
  await expect(page.getByTestId('chain-node-name')).toHaveText('Ephedrine');
  await expect(page.getByTestId('chain-control-list')).toContainText('Table I');
  await expect(page.getByTestId('supplier-row').first()).toBeVisible();
  await page.getByTestId('chain-graph').focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByTestId('chain-node-name')).not.toHaveText('Ephedrine');

  // The start site, not yet worked.
  await page.keyboard.press('7');
  await expect(page.getByRole('heading', { name: 'Sites' })).toBeVisible();
  await expect(page.getByTestId('site-row')).toHaveCount(1);
  await expect(page.getByTestId('site-name')).toHaveText('Site 1: Cannabis');
  await expect(page.getByTestId('site-not-produced')).toBeVisible();

  // Open a greenhouse in the home plaza and move the root's crew to it.
  await page.getByTestId('open-site-kind').click();
  await page.getByRole('option', { name: 'field' }).click();
  await page.getByTestId('open-site-product').click();
  await page.getByRole('option', { name: 'Cannabis' }).click();
  await page.getByTestId('open-site-tier').click();
  await page.getByRole('option', { name: /^Makeshift/ }).click();
  await page.getByTestId('open-site-family').click();
  await page.getByRole('option', { name: 'Greenhouse cultivation' }).click();
  await page.getByTestId('open-site-submit').click();
  await expect(page.getByTestId('site-row')).toHaveCount(2);
  await page.getByTestId('site-row').nth(1).click();
  await expect(page.getByTestId('site-name')).toHaveText('Site 2: Cannabis');
  await page.getByTestId('site-crew-pick').click();
  await page.getByRole('option', { name: 'The root (members in no unit)' }).click();
  await expect(page.getByTestId('site-crew')).toContainText('The root');

  // A month passes: the new site works and its lots sell.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await expect(page.getByTestId('site-name')).toHaveText('Site 2: Cannabis');
  await expect(page.getByTestId('site-output')).toHaveText(/^[1-9]\d* lots$/);
  await page.getByTestId('explain-site-output').click();
  await expect(page.getByTestId('supply-explain-output')).toBeVisible();
  await expect(page.getByTestId('supply-explain-total')).toHaveText(/lots$/);
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-site-quality').click();
  await expect(page.getByTestId('supply-explain-quality')).toBeVisible();
  await page.keyboard.press('Escape');

  // A second month: from PL-M3c, lots spend a month on the start route before they sell.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Mar 2006');

  // The Markets screen: cannabis sold; its margin explained; a sell cap set.
  await page.keyboard.press('8');
  await expect(page.getByRole('heading', { name: 'Markets' })).toBeVisible();
  await expect(page.getByTestId('market-row')).toHaveCount(5); // PL-M7c: heroin and cocaine join
  await expect(page.getByTestId('market-history-row')).toHaveCount(2); // a row a month
  await page.getByTestId('explain-margin-cannabis').click();
  await expect(page.getByTestId('supply-explain-margin')).toBeVisible();
  await page.keyboard.press('Escape');
  await page.getByTestId('market-sell-cap').fill('5');
  await page.getByTestId('market-sell-cap-save').click();
  await expect(page.getByTestId('market-row').first()).toContainText('5');

  // The territory panel lists the home plaza's site.
  await page.keyboard.press('2');
  await page.locator('[data-plaza-key="sierra_sinaloa"]').click();
  await expect(page.getByTestId('plaza-sites')).toHaveText('Sites: Site 1, Site 2');
  await page.keyboard.press('1');
  await expect(page.getByTestId('production-lots')).toContainText('2 sites');
  await expect(page.getByTestId('production-margin')).toContainText('margin');
  await expect(page.locator('body')).not.toContainText(/reliab|informant|potential_ability/i);
});
