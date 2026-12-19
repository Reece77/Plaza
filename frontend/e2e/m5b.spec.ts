import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';

// PL-M5b: the agency and cases. On a fixture save (the aggressive reference player, seed 1, a
// head of security seated) with a discovered case and a suspicion reading: Investigations lists
// the case with its odds as a range and Explain by band; the Agency page shows its bands,
// levels, shocks and warnings with Explain; a Person shows a suspicion range and the three
// actions behind a confirm. No exact odds, budget, pressure or heat value is on any page.

const RANGE = /^\d{1,3}–\d{1,3}%$/;
const TERM_BANDS = /^(none|low|moderate|high)$/i; // badges render in capitals

test('agency and cases: ranges, Explain by band, suspicions, and no exact value', async ({
  page,
}) => {
  test.setTimeout(120_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'cases'], {
    cwd: '../backend',
    stdio: 'ignore',
  });

  // Investigations: a discovered case, its odds a range, Explain by band.
  // Wait for the save's first answer, as m3c's fixture test does (a cold open takes seconds).
  const loaded = page.waitForResponse((r) => r.url().endsWith('/api/saves/cases/cases'));
  await page.goto('/game/cases/investigations');
  expect((await loaded).ok()).toBe(true);
  await expect(page.getByRole('heading', { name: 'Investigations' })).toBeVisible();
  const row = page.getByTestId('case-row').first();
  await expect(row).toBeVisible();
  await expect(row.getByTestId('case-odds')).toHaveText(RANGE);
  const [low, high] = ((await row.getByTestId('case-odds').textContent()) ?? '')
    .replace('%', '')
    .split('–')
    .map(Number);
  expect(high).toBeGreaterThan(low);
  await row.getByTestId('case-explain').click();
  await expect(page.getByTestId('agency-explain')).toBeVisible();
  for (const term of await page.getByTestId('agency-explain-term').allInnerTexts()) {
    expect(term.split('\n').pop()?.trim()).toMatch(TERM_BANDS);
  }
  await page.keyboard.press('Escape');

  // The Agency page: bands, levels, past shocks, warnings with Explain, the death note.
  await page.goto('/game/cases/agency');
  await expect(page.getByTestId('agency-screen')).toBeVisible();
  await expect(page.getByTestId('agency-budget')).toContainText(/lean|steady|growing|lavish/);
  await expect(page.getByTestId('agency-pressure')).toContainText(/low|moderate|high|intense/);
  await expect(page.getByTestId('agency-capabilities')).toContainText('level');
  await expect(page.getByTestId('agency-death-note')).toHaveText('Leader death: not in v1');
  await expect(page.getByTestId('warning-row').first()).toBeVisible();
  await page.getByTestId('warning-explain').first().click();
  await expect(page.getByTestId('agency-explain-term').first()).toBeVisible();
  await page.keyboard.press('Escape');
  // No exact budget, pressure or utility on the page: the cards hold words only.
  for (const id of ['agency-budget', 'agency-pressure']) {
    expect(await page.getByTestId(id).innerText()).not.toMatch(/\d/);
  }

  // A Person: the suspicion reading is a range of words, and the actions sit behind a confirm.
  await page.goto('/game/cases/people/3');
  await expect(page.getByTestId('suspicion-range')).toContainText(
    /(none|slight|some|strong|grave) to (none|slight|some|strong|grave)/,
  );
  await page.getByTestId('suspect-cut-out').click();
  await expect(page.getByTestId('suspect-confirm')).toBeVisible();
  await page.getByRole('button', { name: 'Cancel' }).click();
  await expect(page.getByTestId('suspect-confirm')).toHaveCount(0);

  // Nowhere a hidden value: no informant flag, true odds or intel.
  await expect(page.locator('body')).not.toContainText(/true_odds|intel_bp|informant_risk/i);
});
