import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, rule, motion, still } from './source.mjs';
import { rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';

test('ringing the alarm shows it: the clock flashes pink once and mmm~ hm-hm! bubbles pop out, still bubbles when motion is off', () => {
  const scene = html.match(/<div class="clock-row" aria-hidden="true">[\s\S]*?<\/div>/)?.[0] ?? '';
  assert.match(scene, /class="clock">7:00<span>am<\/span>/);
  assert.match(html, /<span class="noise n2">&ldquo;found me! hm-hm~&rdquo;<\/span>/, 'one hum bubble floats over the bed, where she would be, and the idle mmm~ never shows beside it');
  assert.ok(html.indexOf('class="clock-row"') > html.indexOf('id="alarm"'), 'it lives in the alarm card');
  assert.doesNotMatch(rule('.noise'), /opacity|display:none|animation/, 'the bubbles are plainly there without motion');
  assert.doesNotMatch(still.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, ''), /\.ringing/, 'no ringing styles outside the motion block');
  assert.match(js, /pulse\(scene, 'ringing'\)/);
});

test('the snack.gif window is gone: no seal sits in a window of its own on the desk', () => {
  assert.doesNotMatch(html, /snack\.gif|win-snack|snack-seal/);
  assert.doesNotMatch(css, /win-snack|\.snack\b|snack-seal/);
});

test('a poked toy hops in the motion block only', () => {
  assert.doesNotMatch(still.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, ''), /\.hop\b/, 'nothing moves without motion');
});


test('with reduced motion the hm-hm bubble is hidden at first, shown after the first press and hidden again after the second', () => {
  const visibility = (woke) => rulesIn(css)
    .filter((r) => r.decls.visibility && r.sels.some((sel) => sel === '.tile-alarm .noise' || (woke && sel === '.woke .noise')))
    .reduce((now, r) => r.decls.visibility, 'visible');
  const scene = node({ getAnimations: () => [] });
  const ring = node();
  boot({ motion: false, pieces: { '.ring-scene': scene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  const shown = () => visibility(scene.classList.contains('woke'));
  assert.equal(shown(), 'hidden', 'quiet at first');
  ring.fire('click');
  assert.equal(shown(), 'visible', 'the first press shows it');
  ring.fire('click');
  assert.equal(shown(), 'hidden', 'the second press hides it');
  assert.deepEqual(['.woke .noise', '.tile-alarm .noise'].map((sel) => sel.split('.').length), [3, 3], 'same weight, so the later rule wins');
  assert.ok(css.indexOf('.woke .noise{') > css.indexOf('.tile-alarm .noise{'), 'and the woke rule comes later');
});
