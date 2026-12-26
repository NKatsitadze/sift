import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const KEY = 'sift-demo:v1';
const row = (page: Page, title: string) => page.getByRole('group', { name: 'Jobs' }).getByRole('button').filter({ hasText: title });
const group = (page: Page, name: string) => page.getByRole('group', { name: 'Jobs' }).getByRole('button', { name });
const detail = (page: Page) => page.getByRole('region', { name: 'Job details' });
const title = (page: Page) => detail(page).getByRole('heading', { level: 2 });
const actions = (page: Page) => page.getByRole('group', { name: 'Actions for this job' });
const menu = (page: Page) => page.getByRole('navigation', { name: 'Main' });
const total = (page: Page, text: string) => expect(page.getByRole('status').filter({ hasText: /\d jobs?/ })).toHaveText(text);
const isPhone = () => test.info().project.name === 'phone';
const TOP = 'Senior Full Stack Engineer (React, Node.js)';

async function open(page: Page, name: string) {
  await row(page, name).first().click();
  await expect(title(page)).toHaveText(name);
}
/** On phones an open job covers the list and the menu. */
async function toList(page: Page) {
  const back = page.getByRole('button', { name: 'Back to list' });
  if (await back.isVisible()) await back.click();
  await expect(menu(page)).toBeVisible();
}
async function accessible(page: Page) {
  // A message that is still fading in has too little contrast for a moment.
  await page.waitForFunction(() => [...document.querySelectorAll('[data-sonner-toast]')].every((one) => getComputedStyle(one).opacity === '1'));
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((one) => `${one.id}: ${one.nodes[0]?.html}`)).toEqual([]);
}

/** Every test also proves that the demo talks to no other address and has no errors. */
let problems: string[] = [];
test.beforeEach(({ page, context }) => {
  problems = [];
  context.on('request', (request) => {
    if (!/^(?:http:\/\/localhost:3200\/|data:|blob:)/.test(request.url())) problems.push(`contacted ${request.url()}`);
  });
  page.on('pageerror', (error) => problems.push(error.message));
  page.on('console', (message) => { if (message.type() === 'error') problems.push(message.text()); });
});
test.afterEach(() => expect(problems).toEqual([]));

test('opens without signing in, says it is a demo, and stays out of search engines', async ({ page, request }) => {
  await page.goto('/');
  await total(page, '10 jobs');
  await expect(page.getByRole('banner')).toContainText('Demo: invented jobs');
  await expect(menu(page).getByRole('link', { name: 'Saved 3' })).toBeVisible();
  await expect(menu(page).getByRole('link', { name: 'Applied 2' })).toBeVisible();
  await expect(row(page, TOP)).toContainText(/Today|Yesterday/)   // before 08:20 the latest search was yesterday's;
  await accessible(page);
  const home = await request.get('/');
  expect(home.headers()['x-robots-tag']).toContain('noindex');
  expect(home.headers()['content-security-policy']).toContain("default-src 'self'");
  expect(await (await request.get('/robots.txt')).text()).toContain('Disallow: /');
});

test('sections, filters and groups', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('group', { name: 'Jobs' }).getByRole('heading', { level: 2 })).toHaveText(['Top match 3', 'Strong match 4', 'Good match 3', 'Hidden jobs 2']);
  await page.getByRole('button', { name: 'Filters', exact: true }).click();
  await page.getByLabel('Salary shown').check();
  await total(page, '8 of 10 jobs');
  await page.getByLabel('Source').selectOption('site:board_a');
  await accessible(page);
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await page.getByLabel('Search jobs').fill('zzz');
  await page.getByRole('button', { name: 'Show all 10' }).click();
  await page.getByRole('button', { name: /^Check/ }).click();
  await total(page, '5 jobs');
  await expect(group(page, 'Not scored 1')).toBeVisible();
  await page.getByRole('button', { name: /^Lower/ }).click();
  await total(page, '6 jobs');
  await open(page, 'Founding Engineer (AI)');
  await expect(detail(page)).toContainText('Looks like an early-stage startup');
  await accessible(page);
});

test('save, undo, apply, keep a note, and find it all after a refresh', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await actions(page).getByRole('button', { name: 'Save' }).click();
  await expect(title(page)).toHaveText('AI Product Engineer');
  await page.getByRole('button', { name: 'Undo' }).click();
  await expect(title(page)).toHaveText(TOP);
  await actions(page).getByRole('button', { name: 'Save' }).click();
  await toList(page);
  await menu(page).getByRole('link', { name: 'Saved 4' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Saved 4');
  await open(page, TOP);
  await page.getByLabel('My note').fill('Ask about the trial period');
  await expect(page.getByText('Note saved')).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('My note')).toHaveValue('Ask about the trial period');
  await accessible(page);
  await actions(page).getByRole('button', { name: 'I applied' }).click();
  await expect(page.getByText('Marked as applied')).toBeVisible();
  await toList(page);
  await menu(page).getByRole('link', { name: 'Applied 3' }).click();
  await open(page, TOP);
  await expect(page.getByLabel('My note')).toHaveValue('Ask about the trial period');
  await expect(page.getByLabel('Applied on')).not.toHaveValue('');
  await toList(page);
  await menu(page).getByRole('link', { name: 'Matches' }).click();
  await total(page, '9 jobs');
});

test('just hide it, without a reason', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await page.getByRole('button', { name: 'Not for me' }).click();
  await page.getByRole('menuitem', { name: 'Just hide it' }).click();
  await page.reload();
  await toList(page);
  await group(page, 'Hidden jobs 3').click();
  await expect(row(page, TOP)).toBeVisible();
  await expect(row(page, TOP)).not.toContainText('You said');
});

test('hide with a reason, put it back, and undo that', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await page.getByRole('button', { name: 'Not for me' }).click();
  await page.getByRole('menuitem', { name: 'Too senior or too junior' }).click();
  await toList(page);
  await group(page, 'Hidden jobs 3').click();
  await expect(row(page, TOP)).toContainText('You said: Too senior or too junior');
  await open(page, TOP);
  await page.getByRole('button', { name: 'Put back in Matches' }).click();
  await toList(page);
  await expect(group(page, 'Hidden jobs 2')).toBeVisible();
  await page.getByRole('listitem').filter({ hasText: 'Moved back to Matches' }).getByRole('button', { name: 'Undo' }).click();
  await expect(group(page, 'Hidden jobs 3')).toBeVisible();
  await expect(row(page, TOP)).toContainText('You said: Too senior or too junior');
});

test('a written reason is kept', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await page.getByRole('button', { name: 'Not for me' }).click();
  await page.getByRole('menuitem', { name: 'Something else' }).click();
  await page.getByLabel('What’s wrong with it?').fill('Night shifts');
  await page.getByRole('button', { name: 'Hide this job' }).click();
  await toList(page);
  await group(page, 'Hidden jobs 3').click();
  await expect(row(page, TOP)).toContainText('You said: Night shifts');
});

test('blocking a company reaches the profile, and leaves its saved job', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await page.getByRole('button', { name: 'Not for me' }).click();
  await page.getByRole('menuitem', { name: 'Never show this company' }).click();
  await expect(page.getByText('You won’t see Zephanta again')).toBeVisible();
  await toList(page);
  await total(page, '9 jobs');
  await expect(menu(page).getByRole('link', { name: 'Saved 3' })).toBeVisible();
  await menu(page).getByRole('link', { name: 'Profile' }).click();
  await expect(page.getByLabel('Companies to never show')).toHaveValue('Orlindel, Zephanta');
  await menu(page).getByRole('link', { name: 'Matches' }).click();
  await total(page, '9 jobs');
});

test('the profile checks what is typed, saves, and Reset brings everything back', async ({ page }) => {
  await page.goto('/');
  await open(page, TOP);
  await actions(page).getByRole('button', { name: 'Save' }).click();
  await toList(page);
  await menu(page).getByRole('link', { name: 'Profile' }).click();
  await accessible(page);
  await page.getByLabel('Years of experience').fill('');
  await page.getByRole('button', { name: 'Save profile' }).click();
  await expect(page.locator('#years-error')).toBeVisible();
  await page.getByLabel('Years of experience').fill('7');
  await page.getByRole('button', { name: 'Save profile' }).click();
  await expect(page.getByText('Saved in this browser')).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('Years of experience')).toHaveValue('7');
  await page.getByRole('button', { name: 'Reset' }).click();
  await expect(page).toHaveURL('/');
  await total(page, '10 jobs');
  await expect(menu(page).getByRole('link', { name: 'Saved 3' })).toBeVisible();
  await menu(page).getByRole('link', { name: 'Profile' }).click();
  await expect(page.getByLabel('Years of experience')).toHaveValue('5');
});

test('every link to the outside world explains itself instead', async ({ page, context }) => {
  for (const path of ['/', '/saved', '/applied', '/profile']) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1 })).toBeAttached();
    if (path !== '/profile') await page.getByRole('group', { name: 'Jobs' }).getByRole('listitem').getByRole('button').first().click();
    const links = await page.locator('a[href]').evaluateAll((all) => all.map((one) => new URL((one as HTMLAnchorElement).href).origin));
    expect(new Set(links), path).toEqual(new Set(['http://localhost:3200']));
  }
  await page.goto('/');
  await open(page, 'Senior Frontend Engineer');
  for (const [name, heading] of [['Open job', 'This job is invented'], ['Company info', 'This company is invented'], ['Research company', 'This company is invented'],
    ['Demo job board A', 'This job board is invented']] as const) {
    const [tab] = await Promise.all([context.waitForEvent('page'), page.getByRole('link', { name }).click()]);
    await expect(tab.getByRole('heading', { level: 1 })).toHaveText(heading);
    await accessible(tab);
    await tab.close();
  }
  if (isPhone()) return;
  const [tab] = await Promise.all([context.waitForEvent('page'), page.keyboard.press('o')]);
  await expect(tab).toHaveURL('/original?what=job');
});

test('broken stored data means a fresh start', async ({ page }) => {
  await page.addInitScript((key) => localStorage.setItem(key, '{"changes": 5'), KEY);
  await page.goto('/');
  await total(page, '10 jobs');
});

test('works when the browser allows no storage', async ({ page }) => {
  await page.addInitScript(() => {
    for (const name of ['getItem', 'setItem', 'removeItem'] as const) Storage.prototype[name] = () => { throw new Error('blocked'); };
  });
  await page.goto('/');
  await open(page, TOP);
  await actions(page).getByRole('button', { name: 'Save' }).click();
  await toList(page);
  await menu(page).getByRole('link', { name: 'Saved 4' }).click();
  await expect(row(page, TOP)).toBeVisible();
});

test('a change in one tab shows in the other', async ({ page, context }) => {
  await page.goto('/');
  await total(page, '10 jobs');
  const other = await context.newPage();
  await other.goto('/');
  await open(other, TOP);
  await actions(other).getByRole('button', { name: 'Save' }).click();
  await total(page, '9 jobs');
});

test('phone: the Back button returns to the list', async ({ page }) => {
  test.skip(!isPhone());
  await page.goto('/');
  await open(page, 'AI Product Engineer');
  await page.goBack();
  await expect(detail(page)).toBeHidden();
  await expect(page).toHaveURL('/');
});

test('desktop: keyboard, and a dragged list width that is remembered', async ({ page }) => {
  test.skip(isPhone());
  await page.goto('/');
  await expect(title(page)).toHaveText(TOP);
  await page.keyboard.press('j');
  await expect(title(page)).toHaveText('AI Product Engineer');
  await page.keyboard.press('s');
  await expect(title(page)).toHaveText('Senior Frontend Engineer');
  const list = page.getByRole('group', { name: 'Jobs' });
  const width = async () => Math.round((await list.boundingBox())?.width ?? 0);
  const usual = await width();
  await page.getByRole('separator', { name: 'Width of the job list' }).press('ArrowRight');
  await expect.poll(width).toBe(usual + 24);
  await page.reload();
  await expect.poll(width).toBe(usual + 24);
  await menu(page).getByRole('link', { name: 'Saved 4' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Saved 4');
  await expect.poll(width).toBe(usual + 24);
});

test('nothing is wider than the screen', async ({ page }) => {
  for (const path of ['/', '/saved', '/applied', '/profile', '/original']) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1 })).toBeAttached();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), path).toBeLessThanOrEqual(0);
  }
});

/** Not a test of behavior: takes pictures. Runs only with SHOTS=1. */
for (const theme of ['light', 'dark'] as const) {
  test(`shots ${theme}`, async ({ page }, info) => {
    test.skip(!process.env.SHOTS);
    await page.emulateMedia({ colorScheme: theme });
    const shot = async (name: string) => {
      await page.waitForTimeout(400);
      await page.screenshot({ path: `test-results/shots/${info.project.name}-${theme}-${name}.png` });
      await accessible(page);
    };
    await page.goto('/');
    await total(page, '10 jobs');
    await shot('matches');
    await open(page, 'AI Product Engineer');
    await shot('job');
    for (const name of ['saved', 'applied', 'profile', 'original']) {
      await page.goto(`/${name}`);
      await expect(page.getByRole('heading', { level: 1 })).toBeAttached();
      await shot(name);
    }
    await page.goto('/');
    await page.getByRole('button', { name: /^Lower/ }).click();
    await shot('lower');
  });
}
