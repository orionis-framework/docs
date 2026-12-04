// Usage: node navegador.cjs <installed playwright-core> <URL of local preview> [screenshot-directory]
const { chromium } = require(process.argv[2]);
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const url = process.argv[3];
const evidence = process.argv[4];
if (evidence) fs.mkdirSync(evidence, { recursive: true });

function sampleContrast(element) {
  // Canvas converts the computed CSS color (including modern color syntax) to sRGB.
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const chain = [];
  for (let node = element; node; node = node.parentElement) chain.unshift(node);
  ctx.fillStyle = 'white';
  ctx.fillRect(0, 0, 1, 1);
  for (const node of chain) {
    const style = getComputedStyle(node);
    if (style.backgroundImage !== 'none' || Number(style.opacity) !== 1) {
      throw new Error('The sample needs pixel inspection because its background includes an image or opacity');
    }
    ctx.fillStyle = style.backgroundColor;
    ctx.fillRect(0, 0, 1, 1);
  }
  function luminance() {
    const linear = Array.from(ctx.getImageData(0, 0, 1, 1).data.slice(0, 3), byte => {
      const c = byte / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
  }
  const bg = luminance();
  ctx.fillStyle = getComputedStyle(element).color;
  ctx.fillRect(0, 0, 1, 1);
  const fg = luminance();
  return (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05);
}

async function check(browser, width, lang) {
  const other = lang === 'en' ? 'es' : 'en';
  const page = await browser.newPage({ viewport: { width, height: 860 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    const response = await page.goto(url + '/' + lang + '/getting-started/quick-start');
    assert.equal(response.status(), 200);
    await page.locator('main h1').waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'), lang);
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(() => document.activeElement.getAttribute('href')), '#_top');
    if (evidence) await page.screenshot({ path: path.join(evidence, lang + '-' + width + '.png') });
    const toggle = page.locator('orionis-menu-toggle button');
    if (width < 800) {
      await toggle.click();
      assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
      await page.keyboard.press('Escape');
      assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
      assert.equal(await toggle.evaluate(node => document.activeElement === node), true);
      await toggle.click();
    }
    const filter = page.locator('orionis-sidebar input');
    await filter.fill(lang === 'en' ? 'Installation' : 'Instalación');
    const install = page.locator('orionis-sidebar [data-page-id="foundation-installation"]');
    await install.click();
    await page.waitForURL('**/' + lang + '/getting-started/installation{,/}');
    if (width < 800) await toggle.click();
    await page.locator('orionis-language-select select:visible').first()
      .selectOption('/' + other + '/getting-started/installation');
    await page.waitForURL('**/' + other + '/getting-started/installation{,/}');
    assert.equal(await page.locator('html').getAttribute('lang'), other);
    await page.locator('button[data-open-modal]').click();
    await page.locator('dialog input.pagefind-ui__search-input').fill('HttpClientProfile');
    await page.locator('dialog .pagefind-ui__result-link').first().waitFor();
    assert.ok((await page.locator('dialog .pagefind-ui__result-link').first().getAttribute('href')).includes('/' + other + '/'));
    await page.keyboard.press('Escape');
    await page.goto(url + '/' + other + '/http-client/configuration');
    if (width < 800) await toggle.click();
    const theme = page.locator('starlight-theme-select select:visible').first();
    for (const mode of ['dark', 'light']) {
      await theme.selectOption(mode);
      assert.equal(await page.locator('html').getAttribute('data-theme'), mode);
      if (width < 800) await page.keyboard.press('Escape');
      const ratios = [];
      for (const selector of ['p', 'p a[href]']) {
        const ratio = await page.locator('main .sl-markdown-content ' + selector).first().evaluate(sampleContrast);
        assert.ok(ratio >= 4.5, [other, width, mode, selector, ratio].join(' '));
        ratios.push(ratio.toFixed(2));
      }
      console.log(other, width, mode, 'contrast (body, link)', ratios.join(', '));
      if (width < 800) await toggle.click();
    }
    if (width < 800) await page.keyboard.press('Escape');
    const dimensions = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    assert.ok(dimensions[0] <= dimensions[1], JSON.stringify(dimensions));
    await page.goto(url + '/' + lang + '/http-client/query');
    await page.waitForURL('**/' + lang + '/http-client/requests#query');
    assert.equal(await page.locator('main #query').count(), 1);
    assert.deepEqual(errors, []);
    console.log(lang, width, 'keyboard, menu filter, installation, translation, Pagefind, themes, table width OK');
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1440, 390]) {
      for (const lang of ['en', 'es']) await check(browser, width, lang);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

