import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  getPageBySlug,
  getTranslations,
  navigationSections,
  documentationRedirects,
} from '../src/utils/documentation-menu.mjs';
import { sidebarSearchText } from '../src/utils/sidebar-search.mjs';

test('every guide has a unique, reversible route in both languages', () => {
  const routes = new Set();
  for (const page of navigationSections.flatMap((section) => section.pages)) {
    const translations = getTranslations(page.id);
    assert.deepEqual(
      translations.map((t) => t.locale),
      ['en', 'es'],
    );
    for (const { slug, locale, title } of translations) {
      assert.ok(slug.startsWith('/' + locale + '/') && title.trim());
      assert.ok(!routes.has(slug), slug);
      routes.add(slug);
      assert.equal(getPageBySlug(slug + '/').id, page.id);
      assert.equal(getPageBySlug(slug).id, page.id);
    }
  }
  assert.equal(getPageBySlug('/en/does-not-exist'), undefined);
});

test('redirects lead directly to a published page', () => {
  for (const [from, to] of Object.entries(documentationRedirects)) {
    assert.equal(getPageBySlug(from), undefined);
    assert.ok(getPageBySlug(to.split('#')[0]), to);
  }
});

test('menu search handles accents, translated labels and multiword IDs', () => {
  const text = sidebarSearchText('Inyección de dependencias', 'service-container');
  for (const query of ['inyeccion', 'InYeCcIóN', 'service container', 'service-container']) {
    assert.ok(text.includes(sidebarSearchText(query)));
  }
});
