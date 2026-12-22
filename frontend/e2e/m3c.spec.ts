import { expect, test } from '@playwright/test';
import { execFileSync } from 'node:child_process';

// PL-M3c: logistics. A new game runs the start route; the Territory map draws it, and its
// panel explains cost, transit time, risk and capacity; a second route is opened, crewed and
// loaded; Continue ships lots, they arrive and sell, and cash comes home; Shipments shows the
// month's flow. A fixture save past stage 2 shows named shipments and their results.
test('logistics: routes on the map, Explain, route actions and Shipments', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Logistics Test Org');
  await page.getByLabel('Leader name').fill('Rosa Paz');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  const slug = new URL(page.url()).pathname.split('/')[2];

  // The start route on the map, with Explain on each term.
  await page.keyboard.press('2');
  await expect(page.getByRole('heading', { name: 'Territory map' })).toBeVisible();
  await expect(page.locator('[data-testid="map-route"][data-open="true"]')).toHaveCount(1);
  await expect(page.getByTestId('route-name')).toHaveText('Highway 15 to Nogales');
  await expect(page.getByTestId('route-path')).toContainText('Culiacán');
  for (const what of ['cost', 'transit', 'risk', 'capacity']) {
    await page.getByTestId(`route-${what}-explain`).click();
    await expect(page.getByTestId(`route-explain-${what}`)).toBeVisible();
    await expect(page.getByTestId('route-explain-total')).not.toBeEmpty();
    await page.keyboard.press('Escape');
  }
  await page.getByTestId('routes-toggle').getByText('All').click();
  await expect(page.getByTestId('map-route')).toHaveCount(20); // v1's nine and PL-M14's eleven

  // A crew unit to work a second route (made through the actions endpoint).
  const made = await page.request.post(`/api/saves/${slug}/actions`, {
    data: { kind: 'create_unit', unit_kind: 'crew', name: 'Drivers' },
  });
  expect(made.ok()).toBeTruthy();

  // Open Sierra to Juárez, crew it and load it.
  await page.getByTestId('route-select').click();
  await page.getByRole('option', { name: 'Sierra to Juárez' }).click();
  await expect(page.getByTestId('route-name')).toHaveText('Sierra to Juárez');
  await page.getByTestId('route-open').click();
  await expect(page.getByTestId('route-close')).toBeVisible();
  await page.reload();
  await page.getByTestId('route-select').click();
  await page.getByRole('option', { name: 'Sierra to Juárez (open)' }).click();
  await page.getByTestId('route-crew-select').click();
  await page.getByRole('option', { name: 'Drivers' }).click();
  await expect(page.getByTestId('route-crew-select')).toHaveValue('Drivers');
  await page.getByTestId('route-load-cannabis').fill('5');
  await page.getByTestId('route-load-cannabis-save').click();
  await expect(page.getByTestId('route-load-cannabis')).toHaveValue('5');
  await page.getByTestId('routes-toggle').getByText('Open').click();
  await expect(page.locator('[data-testid="map-route"][data-open="true"]')).toHaveCount(2);

  // Two months: lots leave, arrive a month later and sell; cash starts home.
  for (const date of ['Feb 2006', 'Mar 2006']) {
    await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
    await expect(page.getByTestId('date')).toHaveText(date);
  }
  await expect(page.getByTestId('route-last')).toBeVisible();

  // Shipments: the month's flow; nothing is named at stage 1.
  await page.getByRole('link', { name: 'Shipments' }).click(); // tenth: no number key
  await expect(page.getByRole('heading', { name: 'Shipments' })).toBeVisible();
  await expect(page.getByTestId('shipments-stage')).toHaveText('1');
  await expect(page.getByTestId('shipments-threshold')).toHaveText('Nothing named yet');
  await expect(page.getByTestId('shipments-lots')).not.toHaveText('0');
  await expect(page.getByTestId('shipment-flow-row').first()).toBeVisible();
  await expect(page.getByTestId('shipment-result-row')).toHaveCount(0);

  // The Overview card and the margin after logistics.
  await page.keyboard.press('1');
  await expect(page.getByTestId('logistics-shipped')).toContainText('lots shipped');
  await expect(page.getByTestId('production-margin')).toContainText('logistics');
  await expect(page.locator('body')).not.toContainText(/informant|potential_ability|loss_share/i);
});

test('logistics: named shipments and their results on a fixture save', async ({ page }) => {
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'named'], {
    cwd: '../backend',
    stdio: 'ignore',
  });
  // Wait for the save's first answer: a cold open of the fixture takes seconds on a slow runner,
  // and the heading shows only with the data (PL-M13: main's e2e missed the 5 s window once).
  const loaded = page.waitForResponse((r) => r.url().endsWith('/api/saves/named/shipments'));
  await page.goto('/game/named/shipments');
  expect((await loaded).ok()).toBe(true);
  await expect(page.getByRole('heading', { name: 'Shipments' })).toBeVisible();
  await expect(page.getByTestId('shipments-threshold')).not.toHaveText('Nothing named yet');
  await expect(page.getByTestId('shipment-result-row').first()).toBeVisible();
  await expect(page.getByTestId('shipment-outcome').first()).toHaveText(
    /Arrived|Arrived late|Partly seized|Seized|Stolen/,
  );
});
