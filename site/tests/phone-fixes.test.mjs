import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, blocks } from './source.mjs';
import { declaredAt } from './css.mjs';

test('HB-95: the form message sits right under the email row', () => {
  assert.match(html, /class="join-row">(?:(?!<div)[^])*?<\/div>\s*<p class="form-note" id="note-hero"/);
});

test('HB-95: on a tall phone the message slot stays under the email row, short phones keep the footnote first', () => {
  assert.match(css, /\n  :where\(\[data-phone=tall\]\) \.hero \.form-note\{order:0\}/);
  assert.equal(declaredAt('.hero .form-note', 23.4).order, '1');
});

test('HB-95: on a phone the join buttons are 44px tall, the taskbar buttons have a 10px gap, and the top join steps aside', () => {
  assert.equal(declaredAt('.join-row .button', 23.4)['min-height'], '2.75rem');
  assert.equal(declaredAt('.join-row .button', 90)['min-height'], undefined);
  assert.equal(declaredAt('.taskbar', 23.4).gap, '10px');
  assert.equal(declaredAt('.nav-join', 23.4).display, 'none');
  assert.notEqual(declaredAt('.nav-join', 90).display, 'none');
  assert.equal(declaredAt('.nav', 23.4)['justify-content'], 'center');
});

test('HB-95: tapping outside a photo window closes it, and the backdrop is a soft tint', () => {
  assert.match(js, /photo\.addEventListener\('click', \(e\) => \{ if \(e\.target === photo && e\.detail < 2\) photo\.close\(\); \}\)/);
  assert.match(css, /\.photo::backdrop\{background:rgba\([^)]*\)\}/);
});

test('HB-95: with reduced motion every tap still answers with a 0.15s brightness blink', () => {
  const calm = blocks(css, '@media (prefers-reduced-motion:reduce)').join('\n');
  for (const cls of ['hop', 'wobble', 'flicker', 'squish', 'poked']) assert.match(calm, new RegExp(`\\.${cls}[,{]`), `${cls} blinks`);
  assert.match(calm, /animation:tap-blink \.15s/);
  assert.match(css, /@keyframes tap-blink\{[^}]*filter:brightness\(/);
});

test('HB-95: the song pill tells a screen reader it is busy while the player loads, and shows no words of its own', () => {
  assert.match(js, /song\.setAttribute\('aria-busy', 'true'\)/);
  assert.equal([...js.matchAll(/song\.removeAttribute\('aria-busy'\)/g)].length >= 2, true, 'cleared on ready and on the fallback tap');
  assert.doesNotMatch(css, /\.song\[aria-busy="true"\]/);
});

test('HB-95: on phones the taller 44px buttons give back their height in the row gap, so the joined note still clears the taskbar at 375x812', () => {
  assert.match(css, /\n  \.join-row \.button\{min-height:2\.75rem\}\n  \.join-row\{row-gap:var\(--s2\)\}\n/);
});

test('HB-95 and John 2026-12-23: on a phone the time machine sits next to Belfy and above every other piece, so nothing covers it', () => {
  const top = Number(declaredAt('.time-machine', 23.4)['z-index']);
  for (const other of ['.win-logo', '.px-seal', '.toy']) assert.ok(top > Number(declaredAt(other, 23.4)['z-index']), `time machine z ${top}, ${other} below it`);
});
