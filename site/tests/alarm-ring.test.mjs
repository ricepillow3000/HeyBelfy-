import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, rule, motion } from './source.mjs';

test('ringing the alarm shows it: the clock flashes pink once and mmm~ hm-hm! bubbles pop out, still bubbles when motion is off', () => {
  const scene = html.match(/<div class="clock-row" aria-hidden="true">[\s\S]*?<\/div>/)?.[0] ?? '';
  assert.match(scene, /class="clock">7:00<span>am<\/span>/);
  assert.match(html, /<span class="noise n2">&ldquo;hm-hm!&rdquo;<\/span>/, 'one hum bubble floats over the bed, where she would be, and the idle mmm~ never shows beside it');
  assert.ok(html.indexOf('class="clock-row"') > html.indexOf('id="alarm"'), 'it lives in the alarm card');
  assert.doesNotMatch(rule('.noise'), /opacity|display:none|animation/, 'the bubbles are plainly there without motion');
  assert.doesNotMatch(css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, ''), /\.ringing/, 'no ringing styles outside the motion block');
  assert.match(js, /pulse\(scene, 'ringing'\)/);
});

test('the snack.gif window is gone: no seal sits in a window of its own on the desk', () => {
  assert.doesNotMatch(html, /snack\.gif|win-snack|snack-seal/);
  assert.doesNotMatch(css, /win-snack|\.snack\b|snack-seal/);
});

test('a poked toy hops in the motion block only', () => {
  assert.doesNotMatch(css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, ''), /\.hop\b/, 'nothing moves without motion');
});

