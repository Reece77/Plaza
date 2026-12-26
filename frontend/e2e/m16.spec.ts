import { execFileSync } from 'node:child_process';
import { expect, test } from '@playwright/test';

// PL-M16: influence. On a fixture save (PL-M5b's `cases` save, seed 1, with politics reach 2 and
// police reach 1 bought where its route case begins, the police line having turned unseen):
// Influence lists the lines with level, target, cost and bands; a target is set through the
// confirm; Explain shows each term; the case Explain shows a reach band. Nothing on a page or in
// the influence response tells that a line has turned, and no chance is shown as a number.

const BANDS = /^(none|low|moderate|high)$/i; // badges render in capitals
const MONEY = /\$[\d,]+/;

test('influence: lines, a target through the confirm, Explain, and no hidden value', async ({
  page,
}) => {
  test.setTimeout(120_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR ?? '';
  expect(saveDir).not.toBe(''); // playwright.config.ts sets it for the API it starts
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'reach'], {
    cwd: '../backend',
    stdio: 'ignore',
  });

  // The screen: a line held at level 2, its cost in money, its bands in words.
  const loaded = page.waitForResponse((r) => r.url().endsWith('/api/saves/reach/influence'));
  await page.goto('/game/reach/influence');
  const first = await loaded;
  expect(first.ok()).toBe(true);
  expect(await first.text()).not.toMatch(/\bturned\b|chance|intel|namer/i);
  await expect(page.getByRole('heading', { name: 'Influence' })).toBeVisible();
  await expect(page.getByTestId('influence-cost')).toHaveText(MONEY);
  const politics = page
    .getByTestId('reach-row')
    .filter({ hasText: 'Local politics' })
    .filter({ has: page.getByTestId('reach-level-cell').getByText(/^2 —/) })
    .first();
  await expect(politics).toBeVisible();
  await expect(politics.getByTestId('reach-cost')).toHaveText(MONEY);
  await expect(politics.getByTestId('reach-exposure')).toHaveText(BANDS);
  await expect(politics.getByTestId('reach-risk')).toHaveText(BANDS);
  const police = page
    .getByTestId('reach-row')
    .filter({ hasText: 'Police' })
    .filter({ has: page.getByTestId('reach-level-cell').getByText(/^1 —/) })
    .first();
  await expect(police).toBeVisible();

  // Set a target through the confirm, reached from the keyboard.
  await politics.getByTestId('reach-set').focus();
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('reach-confirm')).toBeVisible();
  await page.getByTestId('reach-level').click();
  await page.getByRole('option', { name: /^3 —/ }).click();
  const acted = page.waitForResponse((r) => r.url().endsWith('/actions'));
  await page.getByTestId('reach-confirm-set').click();
  expect((await acted).ok()).toBe(true);
  await expect(page.getByTestId('reach-confirm')).toHaveCount(0);
  await expect(politics.getByTestId('reach-target')).toHaveText(/^3 —/);

  // Explain on the line: every section by term; the informant risk as a band, not a number.
  await politics.getByTestId('reach-explain-open').click();
  await expect(page.getByTestId('reach-explain')).toBeVisible();
  await expect(page.getByTestId('reach-explain-line').first()).toBeVisible();
  const risk = page.getByTestId('reach-explain-line').filter({ hasText: 'Informant risk' });
  await expect(risk.locator('td').last()).toHaveText(BANDS);
  await page.keyboard.press('Escape');
  await expect(page.getByTestId('reach-explain')).toHaveCount(0);

  // The case Explain shows the reach at its venue by band.
  await page.goto('/game/reach/investigations');
  const row = page.getByTestId('case-row').first();
  await expect(row).toBeVisible();
  await row.getByTestId('case-explain').click();
  const reach = page.getByTestId('agency-explain-term').filter({ hasText: 'Your reach' });
  await expect(reach).toBeVisible();
  expect((await reach.innerText()).split('\n').pop()?.trim()).toMatch(BANDS);
  await page.keyboard.press('Escape');

  // Before any reveal, nothing tells that the police line turned.
  for (const path of ['influence', 'investigations', 'agency', 'inbox', 'heat']) {
    await page.goto(`/game/reach/${path}`);
    // PL-M19c: the screen's heading comes with its data; before it there is only a spinner, on
    // which this check passed without reading anything. A recruit who "turned down the offer to
    // work as ..." is public news (recruitment_api's recruit_declined) and is set aside.
    await expect(page.locator('main').getByRole('heading', { level: 2 }).first()).toBeVisible();
    const shown = (await page.locator('body').innerText()).replaceAll(
      'turned down the offer to work as',
      '',
    );
    expect(shown, path).not.toMatch(/\bturned\b|feeding the agency/i);
  }
});
