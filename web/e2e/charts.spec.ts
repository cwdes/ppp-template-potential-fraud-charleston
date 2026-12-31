import { expect, test, type Page } from '@playwright/test';

const SITE = !!process.env.SITE;
const PAGE = SITE ? '/ppp' : '/assets/ppp/';
const part = (page: Page, name: string) => page.locator(`[data-ppp="${name}"]`);

test('every chart loads, with no errors and no sideways scroll', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(PAGE);
  for (const name of ['income', 'calculator', 'lenders', 'weeks']) await expect(part(page, name)).toHaveAttribute('data-ready', 'yes');
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  expect(errors).toEqual([]);
});

test('pointing at or tapping a bar reads it', async ({ page, hasTouch }) => {
  await page.goto(PAGE);
  const income = part(page, 'income');
  const chart = income.getByRole('slider');
  await chart.scrollIntoViewIfNeeded();
  const bar = (await income.locator('rect[data-income="96550"]').boundingBox())!;
  const [x, y] = [bar.x + bar.width / 2, bar.y + bar.height / 2];
  if (hasTouch) await page.touchscreen.tap(x, y); else await page.mouse.click(x, y);
  await expect(chart).toHaveAttribute('aria-valuetext', /^\$96,550: 31 loans/);
});

for (const [what, body] of [['missing', null], ['in an unknown version', '{"schema":99}']] as const) {
  test(`the static chart stays when its data is ${what}`, async ({ page }) => {
    await page.route('**/data/lenders.json', (r) => (body ? r.fulfill({ body, contentType: 'application/json' }) : r.fulfill({ status: 404 })));
    await page.goto(PAGE);
    await part(page, 'lenders').scrollIntoViewIfNeeded();
    await expect(part(page, 'lenders')).toHaveAttribute('data-ready', 'failed');
    await expect(part(page, 'lenders')).toContainText(SITE ? 'Fountainhead' : 'Static lender chart');
    await expect(part(page, 'income')).toHaveAttribute('data-ready', 'yes'); // the others carry on
  });
}

test('the static chart comes back if drawing crashes', async ({ page }) => {
  // only the weekly chart writes dates, so only it breaks
  await page.addInitScript(() => { Date.prototype.toLocaleDateString = () => { throw new Error('broken on purpose'); }; });
  await page.goto(PAGE);
  await expect(part(page, 'weeks')).toHaveAttribute('data-ready', 'failed');
  await expect(part(page, 'weeks')).toContainText(SITE ? '67 in one week' : 'Static weekly chart');
  await expect(part(page, 'income')).toHaveAttribute('data-ready', 'yes');
});

test.describe('on the website', () => {
  test.skip(!SITE, 'needs SITE');

  test('other pages download none of it', async ({ page }) => {
    const got: string[] = [];
    page.on('request', (r) => { if (r.url().includes('/assets/ppp/')) got.push(r.url()); });
    for (const path of ['/', '/apps', '/pct', '/photos', '/ask']) await page.goto(path, { waitUntil: 'networkidle' });
    expect(got).toEqual([]);
  });

  test('it loads after moving there from another page, and survives the back button', async ({ page }) => {
    await page.goto('/');
    await page.locator('.projects a[href="/ppp"]').click();
    await expect(part(page, 'income')).toHaveAttribute('data-ready', 'yes');
    await part(page, 'income').getByRole('button', { name: 'Every income' }).click();
    await page.goBack();
    await expect(page).toHaveURL(/\/$/);
    await page.goForward();
    await expect(page).toHaveURL(/\/ppp$/);
    await expect(part(page, 'income').getByText('No other figure passes 31')).toBeVisible();
  });

  test('the page works without JavaScript', async ({ browser }) => {
    const page = await (await browser.newContext({ javaScriptEnabled: false })).newPage();
    await page.goto(`${process.env.SITE}/ppp`);
    await expect(page.getByText('194 loans at $96,700')).toBeVisible();
  });
});
