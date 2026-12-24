import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, html, motion } from './source.mjs';
import { rulesIn, declared } from './css.mjs';

test('John 2026-12-24, nothing glitches: no window moves when the mouse is on it, or its edge slides out from under the mouse and it shakes', () => {
  for (const r of rulesIn(motion).filter((r) => r.sels.some((s) => /\.(tile|window)\b[^ ]*:hover$/.test(s)))) {
    for (const move of ['transform', 'translate', 'scale', 'rotate']) assert.equal(r.decls[move], undefined, `${r.sels.join()} moves the window`);
  }
  assert.doesNotMatch(css, /\.tile:hover\{transform/);
});

test('John 2026-12-24, nothing glitches: if Rive is slow or off, Belfy peeks in once and stays, she never jumps back to do it again', () => {
  assert.match(html, /\.peek\{animation:peek 4s cubic-bezier\(\.3,1\.3,\.5,1\) both\}/);
});

test('John 2026-12-24, nothing glitches: the seal photos draw again when the notes window comes back', () => {
  assert.match(js, /stateMachine: 'Clipping', drawingOptions: 'alwaysDraw' \}/);
});

test('John 2026-12-24, nothing glitches: a tap never rewinds a room Belfy who is still moving, and never makes the bad day one jump back', () => {
  assert.match(js, /const ACTS = \['nudge', 'hello', 'lookout', 'cheer'\];/);
  assert.match(js, /if \(act\.playState === 'finished' && ACTS\.includes\(act\.animationName\)\) act\.currentTime = 0;/);
});

test('John 2026-12-24, nothing glitches: a double click opens a photo and leaves it open, and the window has its full size before the photo loads', () => {
  assert.match(js, /if \(e\.target === photo && e\.detail < 2\) photo\.close\(\);/);
  const photos = [...html.matchAll(/<dialog class="window photo"[^]*?<img ([^>]*)>/g)].map((m) => m[1]);
  assert.equal(photos.length, 4);
  for (const img of photos) {
    const [, w, h] = img.match(/width="(\d+)" height="(\d+)"/);
    assert.ok(img.includes(`style="--w:${w};--h:${h}"`), img);
  }
  assert.equal(declared('.photo img').width, 'min(var(--w) * 1px,100vw - 4rem,(100svh - 9rem) * var(--w) / var(--h))');
});

test('John 2026-12-24, nothing glitches: the cover over a window that is about to open hides the toys in it too', () => {
  const layer = (sel) => Number(declared(sel, motion)['z-index']);
  const toy = Number(declared('.px-seal')['z-index']);
  assert.ok(layer('.js-reveal .reveal.in::after') > toy, 'the cover is above the toys');
  assert.ok(layer('.js-reveal .reveal.in::before') > layer('.js-reveal .reveal.in::after'), 'and the growing outline is above the cover');
});

test('John 2026-12-24, nothing glitches: torn tape goes away with the notes window', () => {
  assert.match(css, /\[data-phone\]:has\(\.win-founder:not\(\.open\)\) \.scrap\{display:none\}/);
});
