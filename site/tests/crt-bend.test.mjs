import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { declared } from './css.mjs';

test('nothing a visitor taps or reads is bent or squeezed by scrolling: no scroll-driven transform on windows or cards, no script, no displacement filter', () => {
  assert.doesNotMatch(css, /edge-bend|crt-bend|perspective\(/);
  assert.doesNotMatch(css, /animation-timeline/);
  assert.doesNotMatch(js, /animation-timeline|ScrollTimeline/, 'no script');
  assert.doesNotMatch(css, /filter:\s*url|feDisplacementMap/, 'no displacement filter');
});

test('the decor layer over the page is hidden from screen readers, never takes a tap and holds no text', () => {
  assert.match(html, /<div class="crt" aria-hidden="true"><\/div>/);
  assert.equal(declared('.crt')['pointer-events'], 'none');
  assert.equal(declared('.crt::after').content, '""');
});
