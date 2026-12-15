import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, motion, blocks } from './source.mjs';
import { rulesIn } from './css.mjs';

const phone = blocks(css, '@media (max-width:47.99rem)').join(' ');
const animated = (sel) => rulesIn(motion).filter((r) => r.sels.includes(sel)).map((r) => r.decls.animation).filter(Boolean);

test('on a phone the time capsule shows its label at rest, since a title never shows on touch, and hides it once the note is open', () => {
  assert.match(phone, /\.nokia::after\{[^}]*content:"press me: time capsule"/);
  assert.match(phone, /\.nokia\[aria-pressed=true\]::after\{display:none\}/);
  assert.match(html, /<button class="nokia"[^>]*title="press me: time capsule"/);
});

test('the phone label fades by itself after a while, with a css animation and no timer', () => {
  assert.match(phone, /\.nokia::after\{[^}]*animation:label-fade [^;}]+/);
  assert.match(css, /@keyframes label-fade\{[^}]*to\{[^}]*visibility:hidden/);
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('with motion allowed the phone hops once about 3s in, by css delay, and Belfy offers her poke line once, by css delay', () => {
  assert.match(animated('.nokia svg').join(), /^nudge \.45s steps\(4,start\) 3s$/);
  assert.match(css, /@keyframes nudge\{40%\{translate:0 -\.6rem\}\}/);
  assert.match(animated('.belfy-hum .hum::before').join(), /^hum-hint [\d.]+s [\d.]+s backwards$/);
  assert.match(css, /@keyframes hum-hint\{[^@]*"poke me, i have moods"/);
});

test('with reduced motion nothing hops or fades: every hint animation lives inside the no-preference block', () => {
  const outside = css.replace(motion, '');
  assert.doesNotMatch(outside.replace(/@keyframes[^{]+\{(?:[^{}]|\{[^}]*\})*\}/g, ''), /animation:(nudge|hum-hint)/);
});

test('the mood words still beat the hint: hover and poke show their own bubble while the hint is on', () => {
  for (const mood of ['curious', 'worried', 'awake', 'glad']) assert.match(css, new RegExp(String.raw`\.win-logo\[data-mood=${mood}\]~\.belfy-hum \.hum::before\{content:"[^"]+"!important\}`));
});

