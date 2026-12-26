import { execFileSync } from 'node:child_process';
import { expect, test, type Page } from '@playwright/test';

// PL-M15: sit-downs, on the practice save `pt-sitdown`'s position (seed 3): a rival at war, a
// council member before the vote and the suppliers. A sit-down reached from War by keyboard and
// played round by round; one with a supplier closed; the links from the other screens; the report
// after the month. No hidden value is in any response.

const SLUG = 'sitdown';
const HIDDEN = /bar_bp|patience|chance|goodwill|receptive|outcome/i;

test.beforeAll(() => {
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, SLUG], {
    cwd: '../backend',
    stdio: 'ignore',
  });
});

async function view(page: Page) {
  const res = await page.request.get(`/api/saves/${SLUG}/sitdowns`);
  expect(await res.text()).not.toMatch(HIDDEN);
  return res.json();
}

test('sit-downs: a truce asked for, a price closed, and the report', async ({ page }) => {
  test.setTimeout(180_000);
  const wars = await (await page.request.get(`/api/saves/${SLUG}/wars`)).json();
  const war = wars.wars.find(
    (w: { status: string; player_role: string }) =>
      w.status === 'active' && w.player_role !== 'none',
  );
  await page.goto(`/game/${SLUG}/wars/${war.id}`);
  await page.getByTestId('war-sitdown').click();
  await expect(page.getByRole('heading', { name: 'Sit-downs' })).toBeVisible();
  await expect(page.getByTestId('counterpart-row').first()).toContainText('A truce');

  // Opened and played from the keyboard: respect, and six months asked for.
  await page.getByTestId('counterpart-row').first().getByRole('button').focus();
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('sitdown-roundno')).toContainText('Round 1 of');
  await expect(page.getByTestId('sitdown-mood')).toHaveText(/at ease/i);
  await page.getByTestId('move-respect').focus();
  await page.keyboard.press('Space');
  await expect(page.getByTestId('move-respect')).toBeChecked();
  await page.getByTestId('ask-0').check();
  await page.getByTestId('sitdown-play').focus();
  await page.keyboard.press('Enter');
  // The answer: another round, or the end (they may have left).
  await expect(
    page.getByTestId('sitdown-round').or(page.getByTestId('sitdown-result')).first(),
  ).toBeVisible();
  if ((await view(page)).current) {
    await expect(page.getByTestId('sitdown-round')).toContainText('A truce of 6 months');
    await page.getByTestId('sitdown-close').click();
  }
  await expect(page.getByTestId('sitdown-result')).toHaveCount(1);

  // A supplier: opened from Supply chain, closed at once; it then waits.
  await page.goto(`/game/${SLUG}/supply`);
  await page.getByTestId('supply-sitdown').click();
  await page
    .getByRole('button', { name: /^Sit down with/ })
    .first()
    .click();
  await expect(page.getByTestId('sitdown-standing')).toContainText('nothing yet');
  await page.getByTestId('sitdown-close').click();
  await expect(page.getByTestId('sitdown-result')).toHaveCount(2);
  await expect(page.getByText(/will sit down again from/).first()).toBeVisible();

  // The Council's link lists the members of the open motions.
  await page.goto(`/game/${SLUG}/council`);
  await page
    .getByTestId(/^council-sitdown-/)
    .first()
    .click();
  await expect(page.getByTestId('counterpart-row').first()).toContainText('A council vote');
  await page.goto(`/game/${SLUG}/shipments`);
  await expect(page.getByTestId('shipments-sitdown')).toBeVisible();

  // The month: the report is in History.
  const state = await (await page.request.get(`/api/saves/${SLUG}/state`)).json();
  if (state.critical_event_id != null) {
    const answer = `/api/saves/${SLUG}/events/${state.critical_event_id}/answer`;
    expect((await page.request.post(answer, { data: { choice: 'A' } })).ok()).toBe(true);
  }
  expect((await page.request.post(`/api/saves/${SLUG}/advance`)).ok()).toBe(true);
  const reports = await page.request.get(`/api/saves/${SLUG}/texts?kind=sitdown_report`);
  const texts = (await reports.json()).texts;
  expect(texts).toHaveLength(2);
  expect(JSON.stringify(texts)).not.toMatch(HIDDEN);
});
