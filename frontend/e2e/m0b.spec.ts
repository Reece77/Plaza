import { expect, test } from '@playwright/test';

// PL-M0b: the territory map draws every plaza and edge from plazas.yaml and can be walked by
// keyboard alone.
test('the territory map draws the v1 map and walks by keyboard', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Map Test Org');
  await page.getByLabel('Leader name').fill('Map Leader');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');

  // The second screen in the navigation, by its number key.
  await page.keyboard.press('2');
  await expect(page.getByRole('heading', { name: 'Territory map' })).toBeVisible();
  await expect(page.getByTestId('map-plaza')).toHaveCount(24);
  await expect(page.getByTestId('map-edge')).toHaveCount(28);
  await expect(page.getByTestId('plaza-row')).toHaveCount(24);

  // One tab stop: focus the map and walk it.
  const map = page.getByTestId('territory-map');
  await map.focus();
  await expect(page.getByTestId('plaza-name')).toHaveText('Culiacán');
  await page.keyboard.press('End');
  await expect(page.getByTestId('plaza-name')).toHaveText('Albuquerque');
  await page.keyboard.press('ArrowDown');
  await expect(page.getByTestId('plaza-name')).not.toHaveText('Albuquerque');
  await page.keyboard.press('Home');
  await expect(page.getByTestId('plaza-name')).toHaveText('Culiacán');
  await page.keyboard.press('ArrowUp');
  await expect(page.getByTestId('plaza-name')).not.toHaveText('Culiacán');
  await expect(map).toBeFocused();
  await expect(page.locator('[role="option"][aria-selected="true"]')).toHaveCount(1);

  // The panel lists neighbours, and a neighbour can be chosen.
  await page.keyboard.press('Home');
  await expect(page.getByTestId('plaza-neighbour')).toHaveCount(3);
  await page.getByTestId('plaza-neighbour').filter({ hasText: 'Mazatlán' }).click();
  await expect(page.getByTestId('plaza-name')).toHaveText('Mazatlán');
});
