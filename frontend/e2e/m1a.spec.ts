import { expect, test } from '@playwright/test';

// PL-M1a: the organisation's members. Create an organisation with a leader age, open People,
// open a crew member and the leader, press Continue, and see the roster again.
test('people and person', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('People Test Org');
  await page.getByLabel('Leader name').fill('Ana Reyes');
  await page.getByLabel('Leader age').fill('41');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await expect(page.getByTestId('members')).toHaveText('9');
  await page.getByRole('link', { name: 'People' }).click();
  await expect(page.getByTestId('person-row')).toHaveCount(9);
  await expect(page.getByTestId('people-count')).toContainText('9 members');
  await page.getByTestId('person-link').nth(1).click();
  await expect(page.getByTestId('person-name')).toBeVisible();
  await expect(page.getByTestId('potential')).not.toBeEmpty();
  await expect(page.getByTestId('attr-production')).toBeVisible();
  await expect(page.getByTestId('profile-unknown')).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/informant/i);
  // PL-M10c: the relationship with the leader, as a label only
  await expect(page.getByTestId('relationship-leader')).toHaveText(
    /^(Hostile|Strained|Neutral|Good|Close)$/,
  );
  await page.getByRole('link', { name: '← People' }).click();
  await page.getByRole('link', { name: 'Ana Reyes' }).click();
  await expect(page.getByText('age 41')).toBeVisible();
  await expect(page.getByTestId('person-relationships')).toHaveCount(0);
  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await page.getByRole('link', { name: 'People', exact: true }).click();
  await expect(page.getByTestId('person-row')).toHaveCount(9);
});
