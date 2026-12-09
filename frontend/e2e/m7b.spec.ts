import { execFileSync } from 'node:child_process';
import { expect, test, type Page } from '@playwright/test';

// PL-M7b: conflict. On a fixture save (the warlord reference player, seed 10, its war crew
// formed next to a rival's plaza in month 14): send the crew from the Territory map and a war
// opens at pressure; open the war, raise its intensity and see the cost rise; open Explain on
// both sides' strength (ours term by term, theirs a range); continue a month and read the
// war's month (the fronts' shift) and Explain on the shift; propose a truce.

const SLUG = 'war';

/** Continue one month; return the new date once the header shows it. */
async function next(page: Page): Promise<void> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  const res = await played;
  expect(res.ok(), `advance: ${res.status()} ${await res.text()}`).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
}

test('conflict: open a war, intensity, Explain, a month at war, a truce', async ({ page }) => {
  test.setTimeout(180_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, SLUG], {
    cwd: '../backend',
    stdio: 'ignore',
  });

  // The map: Culiacán is a rival's, next to ours; sending the war crew opens a war.
  await page.goto(`/game/${SLUG}/territory`);
  await expect(page.getByRole('heading', { name: 'Territory map' })).toBeVisible({
    timeout: 30_000,
  });
  await page.locator('[data-plaza-key="culiacan"]').click();
  await expect(page.getByTestId('plaza-assign')).toHaveText('Open a war');
  await page.getByTestId('plaza-unit-pick').click();
  await page.getByRole('option', { name: 'War crew' }).click();
  await page.getByTestId('plaza-assign').click();
  await expect(page.getByTestId('plaza-war-link')).toBeVisible();
  await page.getByTestId('plaza-war-link').click();

  // The war: ours at pressure; raising it raises the month's cost.
  await expect(page.getByTestId('war-screen')).toBeVisible();
  await expect(page.getByTestId('war-status')).toHaveText(/active/i);
  const ours = page.getByTestId('war-our-side');
  await expect(ours).toContainText('Pressure');
  const before = (await page.getByTestId('war-cost').textContent()) ?? '';
  await page.getByTestId('war-intensity').getByText('Open conflict').click();
  await expect(ours).toContainText('Open conflict');
  await expect(page.getByTestId('war-cost')).not.toHaveText(before);

  // Explain: our strength term by term; theirs an estimate, a range.
  await page.getByTestId('explain-our-strength').first().click();
  await expect(page.getByTestId('war-explain')).toBeVisible();
  await expect(page.getByTestId('war-explain-base')).not.toBeEmpty();
  await page.keyboard.press('Escape');
  await page.getByTestId('explain-their-strength').first().click();
  await expect(page.getByTestId('war-explain-range')).toHaveText(
    /^Strength between [\d.]+ and [\d.]+$/,
  );
  await page.keyboard.press('Escape');

  // A month at war: the fronts' shift is reported, with Explain on it.
  await next(page);
  await expect(page.getByTestId('war-front').first()).toContainText(/[+-]?\d+\.\d/);
  await page.getByTestId('explain-shift').first().click();
  await expect(page.getByTestId('war-explain')).toBeVisible();
  await expect(page.getByTestId('war-explain-total')).not.toBeEmpty();
  await page.keyboard.press('Escape');

  // A truce: proposed, and answered (accepted or refused) in the war's messages.
  await page.getByTestId('war-propose-truce').click();
  await expect(page.getByTestId('war-message').first()).toContainText(/truce/i);
});
