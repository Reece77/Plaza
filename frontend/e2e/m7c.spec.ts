import { expect, test } from '@playwright/test';

// PL-M7c: heroin and cocaine. On a new game: the Supply chain shows heroin's family and its
// plant input, and cocaine's import node; the import node opens the producers panel, where a
// producer's offer is taken to a lane and a delivery plaza, its landed cost Explained (a range
// for losses, never the producer's reliability) and bought behind a confirm; the Sites screen
// lists the import in transit; Continue resolves it and Shipments lists it; the Markets screen
// lists both products.

test('imports: the chain, producers, landed cost, a purchase, Sites and Markets', async ({
  page,
}) => {
  test.setTimeout(180_000);
  const slug = `imports-${Date.now() % 1_000_000}`;
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Imports Test Org',
      leader_name: 'Lucía Soto',
      background: 'smuggler',
      seed: 11,
    },
  });
  expect(made.ok()).toBe(true);
  await page.goto(`/game/${slug}/supply`);
  await expect(page.getByRole('heading', { name: 'Supply chain' })).toBeVisible({
    timeout: 30_000,
  });

  // Heroin: its family accepts the plant input, cited as the 1961 Convention lists it.
  await page.locator('[data-testid="chain-node"][data-key="opium_poppy"]').click();
  await expect(page.getByTestId('chain-node-name')).toHaveText('Opium poppy');
  await expect(page.getByTestId('chain-control-list')).toContainText('Single Convention');
  await page.locator('[data-testid="chain-node"][data-key="cocaine"]').click();
  await expect(page.getByTestId('chain-panel')).toContainText('Imported');

  // Cocaine's import node: three producers with their records and offers.
  await page.locator('[data-testid="chain-node"][data-key="import:cocaine"]').click();
  await expect(page.getByTestId('imports-panel')).toBeVisible();
  await expect(page.getByTestId('producer-row')).toHaveCount(3);
  await expect(page.getByTestId('imports-panel')).not.toContainText(/reliab/i);
  await page.getByTestId('producer-row').first().click();
  await expect(page.getByTestId('producer-offer')).toContainText('lots');

  // A lane and a delivery plaza; the landed cost, Explained; Buy behind a confirm.
  await page.getByTestId('import-lane').click();
  await page.getByRole('option', { name: /Overland from the south/ }).click();
  await page.getByTestId('import-plaza').click();
  await page.getByRole('option', { name: /Nogales/ }).click();
  await page.getByTestId('import-explain').click();
  await expect(page.getByTestId('landed-cost')).toBeVisible();
  await expect(page.getByTestId('landed-cost-loss')).toHaveText(
    /^Lots lost on the lane: [\d.]+% to [\d.]+%$/,
  );
  await page.getByTestId('import-buy').click();
  await expect(page.getByTestId('import-confirm')).toBeVisible();
  await page.getByTestId('import-confirm-yes').click();
  await expect(page.getByTestId('import-bought')).toBeVisible();
  await expect(page.getByTestId('producer-row').first()).toContainText('Delivery in transit');

  // Sites: the import, in transit.
  await page.getByRole('link', { name: 'Sites', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Sites' })).toBeVisible();
  await expect(page.getByTestId('import-stock')).toContainText('Cocaine');
  await expect(page.getByTestId('import-transit-row')).toHaveCount(1);

  // Continue: the month resolves it (arrived or lost); nothing stays in transit for it.
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  expect((await played).ok()).toBe(true);
  await expect(page.getByTestId('date')).toHaveText('Feb 2006');
  await expect(page.getByTestId('import-transit-row')).toHaveCount(0);

  // Shipments: the resolved import, arrived or lost.
  await page.getByRole('link', { name: 'Shipments', exact: true }).click();
  await expect(page.getByTestId('import-shipments')).toBeVisible();
  await expect(page.getByTestId('import-result-row')).toHaveCount(1);

  // Markets: both new products are listed.
  await page.getByRole('link', { name: 'Markets', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Markets' })).toBeVisible();
  await expect(page.getByText('Cocaine').first()).toBeVisible();
  await expect(page.getByText('Heroin').first()).toBeVisible();
});
