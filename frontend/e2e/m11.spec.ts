import { expect, test, type Page } from '@playwright/test';

// PL-M11: the research tree. On a new game: open the Research screen from the navigation,
// start a project, Continue a month and see it run (progress and months left as a range), then
// open a node's Explain. No true progress or rival research reaches the page.

const HIDDEN = /progress_bp|rival_known|rival_projects/i;

async function newGame(page: Page, slug: string, seed: number): Promise<void> {
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Research Org',
      leader_name: 'Marta Ruiz',
      background: 'smuggler',
      seed,
    },
  });
  expect(made.ok()).toBe(true);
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

test('start a project, see it run, and open a node’s Explain', async ({ page }) => {
  test.setTimeout(120_000);
  await newGame(page, 'research-a', 11);
  await page.goto('/game/research-a');
  await page.getByRole('link', { name: 'Research' }).click();
  await expect(page.getByTestId('research-screen')).toBeVisible();
  await expect(page.getByTestId('node-status-routing_1')).toHaveText('Available');
  await expect(page.getByTestId('node-status-routing_2')).toHaveText('Locked');

  const started = page.waitForResponse((r) => r.url().endsWith('/actions') && r.ok());
  await page.getByTestId('start-routing_1').click();
  await started;
  await expect(page.getByTestId('node-status-routing_1')).toHaveText('Running');
  await expect(page.getByTestId('project-routing_1')).toBeVisible();

  await next(page);
  await expect(page.getByTestId('project-months-left')).toHaveText(/left/);
  await expect(page.getByTestId('research-spent')).not.toHaveText(/\$0\.00/);

  await page.getByTestId('explain-node-concealment_1').click();
  await expect(page.getByTestId('research-explain')).toBeVisible();
  await expect(page.getByText(/The agency's interdiction level/)).toBeVisible();
  await expect(page.getByTestId('research-explain-line').first()).toHaveText('-5%');

  const body = await page.request.get('/api/saves/research-a/research');
  expect(HIDDEN.test(await body.text())).toBe(false);
});
