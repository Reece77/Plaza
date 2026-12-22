import { execFileSync } from 'node:child_process';
import { expect, test, type Page } from '@playwright/test';

// PL-M19: the legitimacy exit, on two fixture saves played to the month every condition reads as
// met. `exit-ready` (seed 8): the conditions, the group, Explain, an expansion, then the exit is
// declared and played to its own result screen with the score. `exit-fails` (seed 18): the review
// ends on a broken condition, which the screen names. No hidden value is in any response.

function build(slug: string) {
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, slug], {
    cwd: '../backend',
    stdio: 'ignore',
  });
}

async function declare(page: Page) {
  await page.getByTestId('declare-exit').click();
  await page.getByTestId('legitimacy-confirm-yes').click();
  await expect(page.getByTestId('review-progress')).toContainText('0 of 12 months');
}

/** Plays months through the API until the review has ended. */
async function playReview(page: Page, slug: string) {
  for (let month = 0; month < 12; month += 1) {
    const state = await (await page.request.get(`/api/saves/${slug}/state`)).json();
    if (state.status !== 'active') return;
    if (state.critical_event_id != null) {
      const answer = `/api/saves/${slug}/events/${state.critical_event_id}/answer`;
      expect((await page.request.post(answer, { data: { choice: 'A' } })).ok()).toBe(true);
    }
    expect((await page.request.post(`/api/saves/${slug}/advance`)).ok()).toBe(true);
    const group = await (await page.request.get(`/api/saves/${slug}/legitimacy`)).json();
    if (!group.in_review) return;
  }
}

test('legitimacy: conditions, Explain, the review and the exit result', async ({ page }) => {
  test.setTimeout(180_000);
  build('exit-ready');
  const loaded = page.waitForResponse((r) => r.url().endsWith('/api/saves/exit-ready/legitimacy'));
  await page.goto('/game/exit-ready/legitimacy');
  expect(await (await loaded).text()).not.toMatch(/chance|discovered|true_odds/i);
  for (const key of ['wealth', 'clean_years', 'heat', 'case']) {
    const card = page.getByTestId(`condition-${key}`);
    await expect(card).toContainText('met');
    await expect(card).not.toContainText('not met');
  }
  await expect(page.getByTestId('trace-band')).toHaveText(/^(low|raised|high|severe)$/i);
  await expect(page.getByTestId('business-row').first()).toBeVisible();

  // Explain, reached from the keyboard.
  await page.getByTestId('condition-wealth').getByRole('button', { name: 'Explain' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('legitimacy-explain-line').first()).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByTestId('legitimacy-explain')).toHaveCount(0);

  await declare(page);
  await playReview(page, 'exit-ready');
  await page.goto('/game/exit-ready');
  await expect(page.getByTestId('lawful-exit-banner')).toBeVisible();
  await page.getByTestId('lawful-exit-banner').getByRole('link').click();
  await expect(page.getByTestId('exit-end')).toContainText('every condition met');
  await expect(page.getByTestId('exit-retained')).toHaveText(/^\$[\d,.]+$/);
  await expect(page.getByTestId('exit-business').first()).toBeVisible();
  await expect(page.getByTestId('exit-left-behind')).toContainText('Dirty cash');
  await expect(page.getByTestId('score-line')).toHaveCount(7);
  await expect(page.getByTestId('continue')).toBeDisabled();
});

test('legitimacy: a review that fails names the condition', async ({ page }) => {
  test.setTimeout(180_000);
  build('exit-fails');
  await page.goto('/game/exit-fails/legitimacy');
  await declare(page);
  await playReview(page, 'exit-fails');
  await page.reload();
  await expect(page.getByTestId('exit-attempts')).toContainText('failed');
  await expect(page.getByTestId('declare-exit')).toBeDisabled();
  await expect(page.getByTestId('exit-panel')).toContainText('can be declared again from');
});
