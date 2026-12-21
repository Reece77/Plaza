import { execFileSync } from 'node:child_process';
import { expect, test, type Page } from '@playwright/test';

// PL-M18: the leader's life and succession.
// (a) New game with a lean and a family, then the Leader and Family screens render;
// (b) set lifestyle and protection, Continue, and the leader's account moves (`pt-family`, the
//     leader first paid from clean cash);
// (c) an heir comes of age and is brought in (`pt-family`);
// (d) campaign end offers the dynasty, and Continue plays on into 2036 (`tests/leader_fixture.py`);
// (e) an owner is set cautious on `pt-auto`.
// No hidden value (a chance, a risk, a multiplier, potential) reaches a page's text.

const HIDDEN = /risk_bp|chance|mult|potential|true_/i;

function saveDir(): string {
  const dir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(dir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  return dir;
}

function practice(scenario: string, slug: string): void {
  execFileSync(
    'uv',
    ['run', 'python', '../tools/practice_save.py', scenario, slug, '--save-dir', saveDir()],
    { cwd: '../backend', stdio: 'ignore' },
  );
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

async function pick(page: Page, testId: string, option: RegExp | string): Promise<void> {
  await page.getByTestId(testId).click();
  await page.getByRole('option', { name: option }).click();
}

test('(a) a lean and a family at New game; the Leader and Family screens', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'New game' }).click();
  await page.getByLabel('Organisation name').fill('Life Org');
  await page.getByLabel('Leader name').fill('Marta Ruiz');
  await pick(page, 'lean-picker', 'Discreet');
  await pick(page, 'family-picker', 'A partner and children');
  await page.getByRole('button', { name: 'Break away' }).click();
  await expect(page.getByTestId('date')).toHaveText('Jan 2006');
  const slug = new URL(page.url()).pathname.split('/')[2];

  await page.goto(`/game/${slug}/leader`);
  await expect(page.getByTestId('leader-screen')).toBeVisible();
  await expect(page.getByTestId('known-as')).toContainText('discreet');
  await expect(page.getByTestId('leader-stress')).toBeVisible();
  await expect(page.getByTestId('leader-energy')).toBeVisible();
  await expect(page.getByTestId('trait-discreet')).toBeVisible();
  expect(await page.locator('body').innerText()).not.toMatch(HIDDEN);

  await page.goto(`/game/${slug}/family`);
  await expect(page.getByTestId('family-screen')).toBeVisible();
  await expect(page.getByTestId('partner')).toBeVisible();
  await expect(page.getByTestId('relationship')).toBeVisible();
  await expect(page.getByTestId('no-family')).toHaveCount(0);
  expect(await page.locator('body').innerText()).not.toMatch(HIDDEN);
});

test('(b) lifestyle and protection, Continue, and the account moves', async ({ page }) => {
  test.setTimeout(180_000);
  practice('pt-family', 'life-b');
  const paid = await page.request.post('/api/saves/life-b/actions', {
    data: { kind: 'pay_leader', amount_cents: 5_000_000 },
  });
  expect(paid.ok(), await paid.text()).toBe(true);

  await page.goto('/game/life-b/leader');
  const account = page.getByTestId('leader-account');
  await expect(account).toHaveText("The leader's account: $50,000.00");
  const set = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await pick(page, 'lifestyle', /^Lavish/);
  await set;
  const guarded = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await pick(page, 'protection', /^Some/);
  await guarded;
  await expect(page.getByTestId('lifestyle')).toHaveValue(/^Lavish/);
  await expect(page.getByTestId('protection')).toHaveValue(/^Some/);

  await next(page);
  // $15,000 of lavish living and $5,000 of protection leave the account
  await expect(account).toHaveText("The leader's account: $30,000.00");
  expect(await page.locator('body').innerText()).not.toMatch(HIDDEN);
});

test('(c) an heir comes of age and is brought in', async ({ page }) => {
  test.setTimeout(180_000);
  practice('pt-family', 'life-c');
  await page.goto('/game/life-c/family');
  await expect(page.getByTestId('family-screen')).toBeVisible();
  const bringIn = page.locator('[data-testid^="bring-in-"]').first();
  await expect(bringIn).toBeVisible();
  const done = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await bringIn.click();
  await done;
  await expect(page.getByText(/^Joined /).first()).toBeVisible();
  expect(await page.locator('body').innerText()).not.toMatch(HIDDEN);
});

test('(d) the campaign ends, the dynasty is chosen, and Continue plays into 2036', async ({
  page,
}) => {
  test.setTimeout(240_000);
  execFileSync('uv', ['run', 'python', '-m', 'tests.leader_fixture', saveDir(), 'life-d'], {
    cwd: '../backend',
    stdio: 'ignore',
  });
  await page.goto('/game/life-d/leader');
  const end = page.getByTestId('campaign-end');
  await expect(end).toBeVisible();
  await expect(page.getByTestId('end-campaign')).toBeVisible();
  const chosen = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('continue-dynasty').click();
  await chosen;
  await expect(end).toHaveCount(0);
  await expect(page.getByTestId('campaign-length')).toContainText('2065');
  await next(page);
  await expect(page.getByTestId('date')).toHaveText(/2036$/);
});

test('(e) an owner set cautious on pt-auto', async ({ page }) => {
  test.setTimeout(180_000);
  practice('pt-auto', 'life-e');
  await page.goto('/game/life-e/automation');
  await expect(page.getByTestId('automation-screen')).toBeVisible();
  const done = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('automate-all').click();
  await done;
  const temper = page.getByTestId('temper-production');
  await expect(temper).toHaveValue('Steady');
  const set = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await temper.click();
  await page.getByRole('option', { name: 'Cautious' }).click();
  await set;
  await expect(temper).toHaveValue('Cautious');
  await page.reload();
  await expect(page.getByTestId('temper-production')).toHaveValue('Cautious');
});
