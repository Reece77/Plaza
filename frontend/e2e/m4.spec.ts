import { expect, test } from '@playwright/test';

// PL-M4: two books. A new game buys a retail front in the home plaza (paid from dirty cash
// through the front type's bridge, since the clean book starts empty), sets the dirty cash it
// takes a month, and continues: the front earns lawful revenue, launders, and clean cash rises.
// Each Explain opens; a loan is taken and listed.
test('books: buy a front, launder, Explain and borrow', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Books Test Org');
  await page.getByLabel('Leader name').fill('Ines Vega');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('books-clean-cash')).toHaveText('$0.00');

  // The Books screen: both books side by side, no fronts yet.
  await page.keyboard.press('9');
  await expect(page.getByRole('heading', { name: 'Books' })).toBeVisible();
  await expect(page.getByTestId('book-dirty')).toBeVisible();
  await expect(page.getByTestId('book-clean')).toBeVisible();
  await expect(page.getByTestId('front-row')).toHaveCount(0);
  await expect(page.getByTestId('financier-row')).toHaveCount(4);

  // Buy a retail front in the home plaza.
  await page.getByTestId('buy-front-type').click();
  await page.getByRole('option', { name: /^Retail/ }).click();
  await page.getByTestId('buy-front-plaza').click();
  await page.getByRole('option', { name: 'Sierra Madre (Sinaloa)' }).click();
  await page.getByTestId('buy-front-submit').click();
  await expect(page.getByTestId('front-row')).toHaveCount(1);
  await expect(page.getByTestId('front-not-worked')).toBeVisible();

  // Set the dirty cash it takes a month, below plausible.
  await page.getByTestId('front-amount').fill('2000');
  await page.getByTestId('front-amount-save').click();
  await expect(page.getByTestId('front-row').first()).toContainText('$2,000.00');

  // A month passes: the front runs and clean cash rises.
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await expect(page.getByTestId('front-revenue')).not.toHaveText('$0.00');
  await expect(page.getByTestId('front-arrived')).not.toHaveText('$0.00');
  await expect(page.getByTestId('account-C1000_cash')).not.toHaveText('$0.00');

  // Explain: the laundering, the exposure and an account's balance.
  await page.getByTestId('explain-front-arrived').click();
  await expect(page.getByTestId('books-explain-laundering')).toBeVisible();
  const arrived = await page.getByTestId('front-arrived').textContent();
  await expect(page.getByTestId('books-explain-total')).toHaveText(arrived ?? '');
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-front-exposure').click();
  await expect(page.getByTestId('books-explain-exposure')).toBeVisible();
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-account-C1000_cash').click();
  await expect(page.getByTestId('account-explain')).toBeVisible();
  const clean = await page.getByTestId('account-C1000_cash').textContent();
  await expect(page.getByTestId('account-explain-total')).toHaveText(clean ?? '');
  await expect(page.getByTestId('account-line').first()).toBeVisible();
  await page.keyboard.press('Escape');

  // Borrow from a financier: the loan is listed and explained.
  await page.getByTestId('borrow-financier').click();
  await page.getByRole('option').first().click();
  await page.getByTestId('borrow-amount').fill('10000');
  await page.getByTestId('borrow-submit').click();
  await expect(page.getByTestId('loan-row')).toHaveCount(1);
  await expect(page.getByTestId('loan-outstanding')).toHaveText('$10,000.00');
  await page.getByTestId('explain-loan-1').click();
  await expect(page.getByTestId('books-explain-instalment')).toBeVisible();
  await page.keyboard.press('Escape');

  // The territory panel lists the home plaza's front.
  await page.keyboard.press('2');
  await page.locator('[data-plaza-key="sierra_sinaloa"]').click();
  await expect(page.getByTestId('plaza-fronts')).toHaveText('Fronts: Retail 1');
});
