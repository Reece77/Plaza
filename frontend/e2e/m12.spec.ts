import { expect, test } from '@playwright/test';
import { execFileSync } from 'node:child_process';

// PL-M12: precursor eras and the substitution race. On a fixture save in November 2017 (the
// first fentanyl precursor listing in force): a listed precursor's panel shows its era, the
// control and Explain; the race panel shows the second era's family, startable, with a link to
// Research, where starting it turns the race row to Researching. No unlisted precursor's name
// and no rival's research reaches the page or the API.

const HIDDEN = /reliability|rival_known|rival_projects|progress_bp/i;
const NOT_YET_LISTED = /norfentanyl|4-AP\b|piperidone|APAA|MAPA/i;

test('a control lands, the race opens, and a substitution starts', async ({ page }) => {
  test.setTimeout(180_000);
  const saveDir = process.env.PLAZA_E2E_SAVE_DIR;
  if (!saveDir) throw new Error('PLAZA_E2E_SAVE_DIR is not set');
  execFileSync('uv', ['run', 'python', '-m', 'tests.e2e_fixture', saveDir, 'race'], {
    cwd: '../backend',
  });
  // the first read of a fixture save is cold: wait for its answer, as m16.spec.ts does
  const loaded = page.waitForResponse((r) => r.url().endsWith('/api/saves/race/supply-chain'));
  await page.goto('/game/race/supply');
  expect((await loaded).ok()).toBe(true);
  await expect(page.getByTestId('chain-graph')).toBeVisible();

  await page.locator('[data-testid="chain-node"][data-key="npp"]').click();
  await expect(page.getByTestId('era-badge')).toHaveText('Listed');
  await expect(page.getByTestId('era-control').first()).toContainText('In force Oct 2017');
  await page.getByTestId('explain-precursor').click();
  await expect(page.getByTestId('supply-explain-cost')).toContainText('Listing in force from');
  await expect(page.getByTestId('supply-explain-risk')).toBeVisible();
  await expect(page.getByTestId('supply-explain-tracking')).toBeVisible();
  await page.keyboard.press('Escape');

  await page.locator('[data-testid="chain-node"][data-key="fentanyl_2a"]').click();
  await expect(page.getByTestId('chain-node-name')).toHaveText('Unlisted fentanyl precursor 1');
  await expect(page.getByTestId('era-badge')).toHaveText('Unlisted');

  const race = page.getByTestId('race-fentanyl_era_2');
  await expect(race).toContainText('Open to all Oct 2019');
  await expect(page.getByTestId('race-state-fentanyl_era_2')).toHaveText('Can start');
  await page.getByTestId('explain-race-fentanyl_era_2').click();
  await expect(page.getByTestId('supply-explain-lead')).toBeVisible();
  await page.keyboard.press('Escape');

  await race.getByRole('link', { name: 'Research' }).click();
  await expect(page.getByTestId('research-screen')).toBeVisible();
  const started = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('start-family_fentanyl_era_2').click();
  await started;
  // the Supply chain screen shows the last answer until the new one arrives: wait for it (PL-M19c)
  const refreshed = page.waitForResponse((r) => r.url().endsWith('/api/saves/race/supply-chain'));
  await page.goBack();
  expect((await refreshed).ok()).toBe(true);
  await expect(page.getByTestId('race-state-fentanyl_era_2')).toHaveText('Researching');

  const body = await (await page.request.get('/api/saves/race/supply-chain')).text();
  expect(HIDDEN.test(body)).toBe(false);
  expect(NOT_YET_LISTED.test(body)).toBe(false);
});
