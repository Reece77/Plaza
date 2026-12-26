import { execFileSync } from 'node:child_process';
import { rmSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page } from '@playwright/test';

// PL-M9d: presentation. A new game with the guide: mark a step done, skip one, turn it off.
// Help opens with `?` on every screen in the navigation; the glossary finds "mandate". Play to
// the first sale and see its achievement toast, then the Achievements screen; read the
// Chronicle and Statistics' Rivals and Comparison tabs. Build the 2010 start from New game and
// land in January 2010 at stage 2. On a game-over fixture save, read "what brought us down".

async function next(page: Page): Promise<void> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  expect((await played).ok()).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
}

async function newGame(page: Page, org: string, start?: string): Promise<void> {
  await page.goto('/new');
  await page.getByLabel('Organisation name').fill(org);
  await page.getByLabel('Leader name').fill('Ana Vidal');
  if (start) {
    await page.getByTestId('start-picker').click();
    await page.getByRole('option', { name: start }).click();
  }
  const guide = page.getByTestId('guide-switch');
  if (!(await guide.isChecked())) await guide.check({ force: true });
  await page.getByRole('button', { name: 'Break away' }).click();
}

test('the guide, help, the glossary, an achievement, the Chronicle and Statistics', async ({
  page,
}) => {
  test.setTimeout(300_000);
  // A fresh profile: earlier specs' games share the e2e save folder and earn achievements.
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe('');
  rmSync(join(saveDir, 'profiles'), { recursive: true, force: true });
  const org = `Guide Org ${Date.now() % 100_000}`;
  await newGame(page, org);
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');

  // The guide: month 0's step, done by hand; Continue; month 1's step skipped; then off.
  const panel = page.getByTestId('guide-panel');
  await expect(panel).toBeVisible();
  await expect(page.getByTestId('guide-step-0')).toBeVisible();
  await page.getByTestId('guide-done').click();
  await next(page);
  await expect(page.getByTestId('guide-step-1')).toBeVisible();
  await page.getByTestId('guide-skip').click();
  await expect(page.getByTestId('guide-step-1')).toHaveCount(0);
  await page.getByTestId('guide-off').click();
  await expect(panel).toHaveCount(0);

  // Help on every screen in the navigation, by the `?` key.
  const links = page.getByRole('navigation').getByRole('link');
  const count = await links.count();
  const hrefs: string[] = [];
  for (let i = 0; i < count; i++) {
    const href = (await links.nth(i).getAttribute('href')) ?? '';
    if (href.startsWith('/game/')) hrefs.push(href);
  }
  expect(hrefs.length).toBeGreaterThanOrEqual(19);
  for (const href of hrefs) {
    await page.goto(href);
    await page.locator('body').click({ position: { x: 5, y: 5 } });
    await page.keyboard.press('?');
    const drawer = page.locator('[data-testid^="help-entry-"]');
    await expect(drawer, href).toBeVisible();
    // PL-M19c: one heading, the drawer's own, with no heading inside it
    const headings = page.getByRole('dialog').locator('h1, h2, h3, h4, h5, h6');
    await expect(headings, href).toHaveCount(1);
    await page.keyboard.press('Escape');
    await expect(drawer).toHaveCount(0);
  }

  // The glossary, from Help.
  await page.getByTestId('help-button').click();
  await page.getByRole('link', { name: 'Open the glossary' }).click();
  await page.getByTestId('glossary-search').fill('mandate');
  await expect(page.getByTestId('glossary-term').first()).toContainText('Mandate');

  // Play to the first sale: its achievement toast; then the Achievements screen.
  const slug = new URL(page.url()).pathname.split('/')[2] ?? '';
  await page.goto(`/game/${slug}`);
  const toast = page.getByTestId('achievement-toast').filter({ hasText: 'First sale' });
  for (let i = 0; i < 6 && (await toast.count()) === 0; i++) await next(page);
  await expect(toast).toBeVisible();
  await page.goto(`/game/${slug}/achievements`);
  await expect(page.getByTestId('achievement-first_sale')).toContainText('First sale');
  await page.goto('/');
  await expect(page.getByTestId('menu-achievements')).toContainText('of 27');

  // A year on: the Chronicle and Statistics.
  for (let i = 0; i < 12; i++) {
    expect((await page.request.post(`/api/saves/${slug}/advance`)).ok()).toBe(true);
  }
  await page.goto(`/game/${slug}/history`);
  await expect(page.getByRole('tab', { name: 'Chronicle' })).toHaveAttribute(
    'aria-selected',
    'true',
  );
  await expect(page.getByTestId('chronicle-entry').first()).toBeVisible();
  await page.getByRole('link', { name: 'Statistics', exact: true }).click();
  await expect(page.getByTestId('chart-members')).toBeVisible();
  await page.getByRole('tab', { name: 'Rivals' }).click();
  await expect(page.getByTestId('chart-rival-plazas')).toBeVisible();
  await page.getByRole('tab', { name: 'Comparison' }).click();
  await expect(page.getByTestId('stats-comparison')).toContainText('Dec 2006');
  await page.getByRole('tab', { name: 'Organisation' }).click();
  await page.getByTestId('chart-members').getByText('Table').click();
  await expect(page.getByTestId('chart-members-table')).toContainText('Jan 2006');
  await page.getByTestId('stats-range').getByText('1 year').click();
  await expect(page.getByTestId('chart-members-table')).not.toContainText('Jan 2006');
});

test('the 2010 start is built from New game', async ({ page }) => {
  test.setTimeout(300_000);
  await newGame(page, `Network Org ${Date.now() % 100_000}`, 'A network, January 2010');
  await expect(page.getByTestId('build-progress')).toBeVisible();
  await expect(page.getByTestId('date')).toHaveText('Jan 2010', { timeout: 240_000 });
  const slug = new URL(page.url()).pathname.split('/')[2] ?? '';
  const state = await (await page.request.get(`/api/saves/${slug}/state`)).json();
  expect(state.members).toBeGreaterThanOrEqual(20);
  expect(state.members).toBeLessThan(60);
  await page.goto(`/game/${slug}/history`);
  await expect(page.getByText('before you took charge').first()).toBeVisible();
});

test('what brought us down, on a game-over fixture save', async ({ page }) => {
  test.setTimeout(420_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  // tests/presentation_fixture.py: seed 9, the builder's moves with heavy tax; ends Aug 2014
  // (Oct 2013 before PL-M10c's rule fixes).
  execFileSync('uv', ['run', 'python', '-m', 'tests.presentation_fixture', saveDir, 'ended'], {
    cwd: '../backend',
    stdio: 'ignore',
  });
  // The save's first open reads it in (a 104-month save). The page, not the Overview: each of
  // the Overview's panels reads this large save cold, at once (a follow-up, not this page's).
  expect((await page.request.get('/api/saves/ended/state')).ok()).toBe(true);
  await page.goto('/game/ended/downfall');
  await expect(page.getByTestId('game-over-banner').getByRole('link')).toHaveAttribute(
    'href',
    '/game/ended/downfall',
  );
  await expect(page.getByTestId('date')).toHaveText('Aug 2014');
  await expect(page.getByTestId('continue')).toHaveText('Game over');
  await expect(page.getByTestId('downfall-end')).toContainText('Aug 2014');
  await expect(page.getByTestId('downfall-end')).toContainText('no successor');
  await expect(page.getByText('The road to the end')).toBeVisible();
  await expect(page.getByText('more like it that month').first()).toBeVisible();
  await expect(page.getByTestId('downfall-members')).toBeVisible();
});
