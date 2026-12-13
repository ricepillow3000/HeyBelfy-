import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { declared } from './css.mjs';

test('nothing a visitor taps or reads is bent or squeezed by scrolling: no scroll-driven transform on windows or cards, no script, no displacement filter', () => {
  assert.doesNotMatch(css, /edge-bend|crt-bend|perspective\(/);
  assert.match(css, /\.window,\.tile\{[^}]*animation:open ease-out both;animation-timeline:view\(\);animation-range:entry 0% cover 30%\}/);
  assert.doesNotMatch(js, /animation-timeline|ScrollTimeline/, 'no script');
  assert.doesNotMatch(css, /filter:\s*url|feDisplacementMap/, 'no displacement filter');
});

test('every decor layer that is bent or sits over the page is hidden from screen readers, never takes a tap and holds no text', () => {
  assert.match(html, /<div class="crt" aria-hidden="true"><\/div>/);
  assert.equal(declared('.crt')['pointer-events'], 'none');
  assert.equal(declared('.crt::after').content, '""');
  const curtain = declared('.meet::before');
  assert.equal(curtain['pointer-events'], 'none');
  assert.equal(curtain.content, '""');
  assert.match(curtain['clip-path'], /^ellipse\(/, 'a gentle barrel curve on the pixel curtain');
  assert.ok(css.includes('.meet::before,.join::before{'), 'the same curtain rule serves both bands');
});
