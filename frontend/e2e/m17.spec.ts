import { execFileSync } from 'node:child_process';
import { expect, test, type Page } from '@playwright/test';

// PL-M17: delegation. On the practice save `pt-auto` (stage 2, every seat filled, nothing
// automated; built by the practice tool into the test's save folder):
// (a) Automate everything, Continue three months, then read the digest in the Inbox;
// (b) a one-off proposal stops Holiday, and it is approved on the Automation screen;
// (c) an area is taken back from its screen's header.
// On new games: (d) "Can't automate yet" names the fix; (e) Holiday runs to its end month on a
// quiet save. No true score, draw or mistake reaches a page.

const HIDDEN = /quality|right_from|true_score|mistake|spread/i;

function practice(slug: string): void {
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync(
    'uv',
    ['run', 'python', '../tools/practice_save.py', 'pt-auto', slug, '--save-dir', saveDir],
    { cwd: '../backend', stdio: 'ignore' },
  );
}

async function newGame(page: Page, slug: string, seed: number): Promise<void> {
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Delegation Org',
      leader_name: 'Marta Ruiz',
      background: 'smuggler',
      seed,
    },
  });
  expect(made.ok()).toBe(true);
}

async function automateEverything(page: Page, slug: string): Promise<void> {
  await page.goto(`/game/${slug}/automation`);
  await expect(page.getByTestId('automation-screen')).toBeVisible();
  const done = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('automate-all').click();
  await done;
  for (const area of ['production', 'logistics', 'laundering', 'security', 'recruitment']) {
    await expect(page.getByTestId(`owner-${area}`)).not.toHaveValue('You');
  }
}

async function next(page: Page): Promise<void> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByTestId('continue').click();
  expect((await played).ok()).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
}

test('(a) automate everything on pt-auto, three months, then the digest', async ({ page }) => {
  test.setTimeout(180_000);
  practice('auto-a');
  await automateEverything(page, 'auto-a');
  for (let i = 0; i < 3; i++) {
    const critical = page.getByTestId('critical-banner');
    if (await critical.isVisible()) break; // a critical event is the player's: never an owner's
    await next(page);
  }
  await page.goto('/game/auto-a/inbox');
  const digest = page.getByTestId('digest');
  await expect(digest).toBeVisible();
  await expect(digest).toContainText('Your month');
  await expect(page.locator('[data-testid^="digest-area-"]').first()).toBeVisible();
  expect(await page.content()).not.toMatch(HIDDEN);
});

test('(b) a proposal stops Holiday, and is approved', async ({ page }) => {
  test.setTimeout(180_000);
  practice('auto-b');
  await automateEverything(page, 'auto-b');
  await page.keyboard.press('h');
  const dialog = page.getByRole('dialog', { name: 'Holiday' });
  await expect(dialog).toBeVisible();
  await dialog.getByTestId('holiday-go').click();
  await expect(dialog.getByTestId('holiday-reason')).toHaveText(
    'A proposal waits for your approval.',
    { timeout: 120_000 },
  );
  await expect(dialog.getByTestId('holiday-summary')).toContainText('While you were away');
  await dialog.getByRole('button', { name: 'Close' }).click();

  await page.goto('/game/auto-b/automation');
  await expect(page.getByTestId('automation-screen')).toBeVisible({ timeout: 30_000 });
  const rows = page.getByTestId('proposal-row');
  await expect(rows.first()).toBeVisible();
  const before = await rows.count();
  expect(before).toBeGreaterThan(0);
  const answered = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await rows.first().getByTestId('proposal-approve').click();
  await answered;
  await expect(rows).toHaveCount(before - 1);
});

test('(c) take an area back from its screen', async ({ page }) => {
  test.setTimeout(180_000);
  practice('auto-c');
  await automateEverything(page, 'auto-c');
  await page.goto('/game/auto-c/books');
  const header = page.getByTestId('area-owner-laundering');
  await expect(header).toContainText('Run by');
  const done = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('take-back-laundering').click();
  await done;
  await expect(header).toHaveCount(0);
  await page.goto('/game/auto-c/automation');
  await expect(page.getByTestId('owner-laundering')).toHaveValue('You');
});

test("(d) Can't automate yet names the fix", async ({ page }) => {
  await newGame(page, 'auto-d', 1);
  await page.goto('/game/auto-d/automation');
  await expect(page.getByTestId('cannot-laundering')).toHaveText(
    /^Fill the chief accountant or second-in-command seat, or have an accountant at member rank or above\.$/,
  );
});

test('(e) Holiday runs to its end month on a quiet save', async ({ page }) => {
  test.setTimeout(120_000);
  await newGame(page, 'auto-e', 3);
  await page.goto('/game/auto-e');
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  await page.getByTestId('holiday').click();
  const dialog = page.getByRole('dialog', { name: 'Holiday' });
  await dialog.getByTestId('holiday-until').click();
  await page.getByRole('option', { name: 'Mar 2006' }).click();
  await dialog.getByTestId('holiday-severity').click();
  await page.getByRole('option', { name: 'Critical events only' }).click();
  await dialog.getByTestId('holiday-go').click();
  await expect(dialog.getByTestId('holiday-reason')).toHaveText(
    'The holiday reached its end month.',
    { timeout: 90_000 },
  );
  await expect(dialog.getByTestId('holiday-summary')).toContainText('3 months');
  await dialog.getByRole('button', { name: 'Close' }).click();
  await expect(page.getByTestId('date')).toHaveText('Apr 2006');
});
