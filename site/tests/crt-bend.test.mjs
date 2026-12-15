import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js } from './source.mjs';
import { readFileSync } from 'node:fs';

test('nothing a visitor taps or reads is bent or squeezed by scrolling: no scroll-driven transform on windows or cards, no script, no displacement filter', () => {
  assert.doesNotMatch(css, /edge-bend|crt-bend|perspective\(/);
  assert.doesNotMatch(css, /animation-timeline/);
  assert.doesNotMatch(js, /animation-timeline|ScrollTimeline/, 'no script');
  assert.doesNotMatch(css, /filter:\s*url|feDisplacementMap/, 'no displacement filter');
});

test('the page is flat and normal: no glass layer over it in any page and no .crt rule in the css', () => {
  for (const f of ['index.html', 'privacy.html', 'terms.html']) assert.doesNotMatch(readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), /class="crt"/, f);
  assert.doesNotMatch(css, /\.crt/);
});
