import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

test('John 2026-12-23: nothing is laid over the page any more: the old CRT pillow, the film grain, the rolling band and the VHS edge are all gone, so words and photos stay clear', () => {
  assert.doesNotMatch(html, /class="(crt|film|fx)"|id="vhs"/);
  assert.doesNotMatch(css, /\.(crt|film|fx)\b|filter:url\(/);
  for (const f of ['pillow-wide', 'pillow-tall', 'grain', 'vignette', 'warm', 'dots']) assert.equal(existsSync(new URL(`../img/${f}.svg`, import.meta.url)), false, `${f} is deleted`);
  const covers = rulesIn(css).filter((r) => r.decls.position === 'fixed' && r.decls.inset === '0');
  assert.deepEqual(covers.map((r) => r.sels.join()), [], 'no layer covers the whole screen');
});

test('the hero never asks you to play: no psst note', () => {
  assert.doesNotMatch(html, /class="psst"/);
  assert.doesNotMatch(css, /\.psst/);
});

test('John 2026-12-23: the page sits on one flat, soft blue desk, with no camcorder words, no dots and no glow, and the frames are Win98 gray', () => {
  assert.doesNotMatch(html, /class="(osd|rec|stamp|mark)"/);
  const hero = declared('.hero');
  assert.deepEqual([hero['background-color'], hero['background-image']], ['var(--desk)', undefined]);
  for (const sel of ['.meet', '.note']) assert.deepEqual([declared(sel).background, declared(sel)['background-image']], ['var(--desk)', undefined], sel);
  assert.equal(declared('.js-reveal .reveal.in::after').background, 'var(--desk)', 'the wipe cover is the same blue, so a window opens out of the desk');
  assert.equal(declared(':root')['--sea'], '#7F8FE0', 'a soft sea blue');
  assert.equal(declared(':root')['--icy'], '#C0C0C0', 'John 2026-12-27, "I like the gray on that": frames and menus are Win98 gray');
});

test('John 2026-12-23: 2026-12-26: the desk is a soft lavender, and ink stays readable on it', () => {
  assert.equal(declared(':root')['--desk'], '#B4BFF5');
  assert.ok(ratio(resolve('var(--words)'), resolve('var(--desk)')) >= 4.5, 'ink on the desk holds 4.5 to 1');
});

test('the photo stickers are never pinned: no fixed full-screen rule matches a class the stickers wear, so they stay draggable in the notes', () => {
  const worn = new Set([...html.matchAll(/<button class="(stick[^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)));
  assert.ok(worn.size, 'the stickers are on the page');
  for (const r of rulesIn(css).filter((r) => /position:fixed/.test(r.body ?? '') || declared(r.sels[0])?.position === 'fixed')) {
    for (const sel of r.sels) {
      const only = sel.match(/^\.([\w-]+)$/);
      assert.ok(!only || !worn.has(only[1]), `${sel} is fixed full screen and the stickers wear .${only?.[1]}, so they get pinned`);
    }
  }
});
