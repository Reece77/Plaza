import { expect, test, type Page } from '@playwright/test';

// PL-M8: events. A new game (fixed seed; the mock adapter writes the words) reaches its first
// event in September 2006: open the Inbox, answer it by keyboard and see the response taken.
// A critical event blocks Continue: the banner shows and Continue is disabled until it is
// answered (the state's critical event is supplied by the test, as no seed reaches one in a
// few months; the API's refusal is covered by `test_api_events.py`). Continue to January and
// read the year-end report in History's Reports tab, and the event in its Events tab.

const SEED = 3;

async function next(page: Page): Promise<string> {
  const date = (await page.getByTestId('date').textContent()) ?? '';
  const played = page.waitForResponse(
    (r) => r.url().endsWith('/advance') && r.request().method() === 'POST',
  );
  await page.getByRole('banner').getByRole('button', { name: 'Continue' }).click();
  const res = await played;
  expect(res.ok(), `advance: ${res.status()} ${await res.text()}`).toBe(true);
  await expect(page.getByTestId('date')).not.toHaveText(date);
  return (await page.getByTestId('date').textContent()) ?? '';
}

test('events: the Inbox, an answer by keyboard, a critical pause, History', async ({ page }) => {
  test.setTimeout(240_000);
  const slug = `events-${Date.now() % 1_000_000}`;
  const made = await page.request.post('/api/saves', {
    data: {
      slug,
      org_name: 'Events Test Org',
      leader_name: 'Marta Ruiz',
      background: 'smuggler',
      seed: SEED,
    },
  });
  expect(made.ok()).toBe(true);
  for (let i = 0; i < 7; i++) {
    expect((await page.request.post(`/api/saves/${slug}/advance`)).ok()).toBe(true);
  }
  await page.goto(`/game/${slug}`);
  await expect(page.getByTestId('date')).toHaveText('Aug 2006');
  await expect(await next(page)).toBe('Sep 2006');

  // The Inbox: one event with its responses; the navigation counts it.
  await expect(page.getByTestId('overview-inbox-unread')).toHaveText('1 to answer');
  await page.getByRole('link', { name: 'Inbox (1)', exact: true }).click();
  await expect(page.getByTestId('inbox-screen')).toBeVisible();
  const card = page.locator('[data-testid^="event-"]').first();
  await expect(card).toBeVisible();
  const id = ((await card.getAttribute('data-testid')) ?? '').replace('event-', '');
  await expect(page.getByTestId(`answer-${id}-A`)).toBeVisible();
  const label = ((await page.getByTestId(`answer-${id}-B`).textContent()) ?? '').replace(
    /^B\. /,
    '',
  );

  // Answer by keyboard: B.
  const answered = page.waitForResponse((r) => r.url().endsWith(`/events/${id}/answer`));
  await page.keyboard.press('b');
  expect((await answered).ok()).toBe(true);
  await expect(page.getByTestId(`chosen-${id}`)).toHaveText(`Answered: ${label}`);
  await expect(
    page.getByRole('navigation').getByRole('link', { name: 'Inbox', exact: true }),
  ).toBeVisible();

  // A critical event waiting: the banner, and Continue disabled until it is answered.
  await page.route(`**/api/saves/${slug}/state`, async (route) => {
    const res = await route.fetch();
    const body = { ...(await res.json()), critical_event_id: Number(id) };
    await route.fulfill({ response: res, json: body });
  });
  await page.reload();
  await expect(page.getByTestId('critical-banner')).toBeVisible();
  await expect(page.getByRole('banner').getByRole('button', { name: 'Continue' })).toBeDisabled();
  await page.unroute(`**/api/saves/${slug}/state`);
  await page.reload();
  await expect(page.getByTestId('critical-banner')).toHaveCount(0);
  await expect(page.getByRole('banner').getByRole('button', { name: 'Continue' })).toBeEnabled();

  // Continue to January: the year-end report in History's Reports tab; the event in Events.
  for (let i = 0; i < 3; i++) {
    expect((await page.request.post(`/api/saves/${slug}/advance`)).ok()).toBe(true);
  }
  await page.reload();
  await expect(page.getByTestId('date')).toHaveText('Dec 2006');
  await expect(await next(page)).toBe('Jan 2007');
  await page.getByRole('link', { name: 'History', exact: true }).click();
  await page.getByRole('tab', { name: 'Reports' }).click();
  const report = page.locator('[data-testid^="text-"]').first();
  await expect(report).toContainText('Jan 2007');
  await page.getByRole('tab', { name: 'Events' }).click();
  await page.getByRole('combobox', { name: 'Year' }).click();
  await page.getByRole('option', { name: '2006' }).click();
  await expect(page.getByTestId(`chosen-${id}`)).toHaveText(`Answered: ${label}`);
});
