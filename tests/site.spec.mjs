import { expect, test } from '@playwright/test';

test.beforeEach(async ({ page, baseURL }) => {
  // Keep the tests independent of analytics, CDN access and third-party avatars.
  await page.route('**/*', (route) => {
    const url = new URL(route.request().url());
    return url.origin === new URL(baseURL).origin ? route.continue() : route.abort();
  });
});

for (const lang of ['en', 'es']) {
  test(`${lang} query builder shows a working example next to latest()`, async ({ page }) => {
    await page.goto(`/${lang}/database/query-builder/#latest`);
    await expect(page.locator('main #latest')).toBeVisible();
    const block = page.locator('main pre code').filter({ hasText: '.latest("id")' }).first();
    await expect(block).toBeVisible();
    await expect(block).toContainText('await query.pluck("id")');
    await expect(block).toContainText('[4, 3, 2, 1]');
  });

  test(`${lang} installation, menus and translation`, async ({ page }) => {
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    const response = await page.goto('/' + lang + '/getting-started/installation/');
    expect(response.status()).toBe(200);
    await expect(page.locator('html')).toHaveAttribute('lang', lang);
    await expect(page.locator('main h1')).toBeVisible();
    await expect(page.locator('main pre').first()).toBeVisible();
    await expect(page.locator('main .copy button').first()).toBeAttached();
    const filter = page.locator('#navigation-filter');
    await filter.fill('reactor');
    await expect(page.locator('#orionis-sidebar-tree a:visible').first()).toBeVisible();
    await filter.fill('no-guide-with-this-exact-name');
    await expect(page.locator('#orionis-sidebar-tree a:visible')).toHaveCount(0);
    await page.locator('[data-clear-filter]').click();
    await expect(filter).toHaveValue('');
    await expect(page.locator('dialog .pagefind-ui__search-input')).toBeAttached();
    const target = lang === 'en' ? 'es' : 'en';
    await page
      .locator('orionis-language-select select:visible')
      .first()
      .selectOption('/' + target + '/getting-started/installation');
    await expect(page).toHaveURL(new RegExp('/' + target + '/getting-started/installation/?$'));
    await expect(page.locator('html')).toHaveAttribute('lang', target);
    await expect(page.locator('dialog .pagefind-ui__search-input')).toBeAttached();
    await page.reload();
    await expect(page.locator('main h1')).toBeVisible();
    await expect(page.locator('dialog .pagefind-ui__search-input')).toBeAttached();
    expect(errors).toEqual([]);
  });

  test(`${lang} small screen, navigation and theme`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/' + lang + '/utilities/guidelines/');
    const menu = page.locator('orionis-menu-toggle button');
    await menu.click();
    await expect(menu).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator('#navigation-filter')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(menu).toHaveAttribute('aria-expanded', 'false');
    for (const theme of ['dark', 'light']) {
      await menu.click();
      await page.locator('starlight-theme-select select:visible').first().selectOption(theme);
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
      await page.keyboard.press('Escape');
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  });
}

for (const language of ['en', 'es']) {
  test(language + ' full-text search opens an indexed result', async ({ page }) => {
    await page.goto('/' + language + '/getting-started/');
    await page.locator('site-search button').first().click();
    await page.locator('dialog .pagefind-ui__search-input').fill('Reactor');
    const first = page.locator('dialog .pagefind-ui__result-link').first();
    await expect(first).toBeVisible();
    await expect(first).toHaveAttribute('href', new RegExp('^/' + language + '/'));
    const path = await first.getAttribute('href');
    await first.click();
    await expect.poll(() => new URL(page.url()).pathname.replace(/\/$/, '')).toBe(path.split('#')[0]);
    await expect(page.locator('main h1')).toBeVisible();
  });
}

test('architecture diagrams render as SVG', async ({ page }) => {
  await page.goto('/en/getting-started/architecture-and-lifecycle/');
  await expect(page.locator('[data-mermaid] svg').first()).toBeVisible({ timeout: 20000 });
});

test('unknown routes have a 404 response', async ({ request }) => {
  const res = await request.get('/en/not-a-published-guide/');
  expect(res.status()).toBe(404);
  const errorPage = await request.get('/404.html');
  const html = await errorPage.text();
  expect(html).toContain('Página no encontrada');
  expect(html).toContain('/en/getting-started');
  expect(html).toContain('/es/getting-started');
});

test('copy the installation example and check the clipboard', async ({ browserName, page, context }) => {
  test.skip(browserName !== 'chromium', 'Clipboard permission automation is Chromium-specific.');
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.goto('/es/getting-started/installation/');
  await page.locator('main .copy button').first().click();
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toContain('orionis new shop');
});
