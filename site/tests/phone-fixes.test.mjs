import { boot, node } from './boot.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const shape = (re) => { const [, w, h] = html.match(re); return w / h; };
const logo = shape(/<img class="bubble-word"[^>]* width="(\d+)" height="(\d+)"/);

test('HB-95: the form message sits right under the email row', () => {
  assert.match(html, /class="join-row">(?:(?!<div)[^])*?<\/div>\s*<p class="form-note" id="note-hero"/);
});

test('HB-95: on a phone his drawn join button is 44px tall, each icon on the bar has its own 44px so thumbs never hit two', () => {
  assert.equal(declaredAt('.join-row .drawn', 23.4)['min-height'], '2.75rem');
  for (const sel of ['.start', '.quick']) {
    const own = declaredAt(sel, 23.4);
    assert.deepEqual([own['min-width'], own['min-height'], own.flex], ['2.75rem', '2.75rem', 'none'], sel);
  }
});

test('the logo never runs into the light and dark switch, down to a 320px phone', () => {
  for (const w of [320, 360, 390]) {
    const word = declaredAt('.bubble-word', w / 16);
    const wide = word.height === 'auto' ? px(word.width) : px(word.height) * logo;
    const at = declaredAt('.mode-switch', w / 16);
    const right = w - 12 - px(at['--wide']);
    assert.ok(12 + wide <= right, `${w}px: the logo ends at ${Math.round(12 + wide)} and the switch starts at ${right}`);
  }
});

test('HB-95: tapping outside a photo window closes it, and the backdrop is a soft tint', () => {
  const photo = node({ closed: 0, close() { this.closed++; } });
  boot({ lists: { dialog: [photo] } });
  const press = (target) => { photo.fire('pointerdown', { target }); photo.fire('click', { target, detail: 1 }); };
  press(node());
  assert.equal(photo.closed, 0, 'a tap on the picture keeps it open');
  press(photo);
  assert.equal(photo.closed, 1, 'a tap outside it closes it');
  assert.match(declared('.photo::backdrop').background, /^rgba\([^)]*\)$/);
});

test('HB-95: with reduced motion every tap still answers with a 0.15s brightness blink', () => {
  const calm = blocks(css, '@media (prefers-reduced-motion:reduce)').join('\n');
  for (const cls of ['hop', 'wobble', 'squish', 'poked']) assert.match(calm, new RegExp(`\\.${cls}[,{]`), `${cls} blinks`);
  assert.match(calm, /animation:tap-blink \.15s/);
  assert.match(css, /@keyframes tap-blink\{[^}]*filter:brightness\(/);
});

test('HB-95: the song pill tells a screen reader it is busy while the player loads, and shows no words of its own', () => {
  assert.match(js, /song\.setAttribute\('aria-busy', 'true'\)/);
  assert.equal([...js.matchAll(/song\.removeAttribute\('aria-busy'\)/g)].length >= 2, true, 'cleared on ready and on the fallback tap');
  assert.doesNotMatch(css, /\.song\[aria-busy="true"\]/);
});

