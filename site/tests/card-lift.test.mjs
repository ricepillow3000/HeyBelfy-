import { boot, node } from './boot.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, html, motion, blocks } from './source.mjs';
import { anim, rulesIn, declared, keyframes } from './css.mjs';

test('John 2026-12-24, nothing glitches: no window moves when the mouse is on it, or its edge slides out from under the mouse and it shakes', () => {
  for (const r of rulesIn(motion).filter((r) => r.sels.some((s) => /\.(tile|window)\b[^ ]*:hover$/.test(s)))) {
    for (const move of ['transform', 'translate', 'scale', 'rotate']) assert.equal(r.decls[move], undefined, `${r.sels.join()} moves the window`);
  }
  assert.doesNotMatch(css, /\.tile:hover\{transform/);
});

test('John 2026-12-24, nothing glitches: Belfy comes in once and stays, she never jumps back to do it again (2026-12-27: she is his drawing now, so nothing swaps in for her)', () => {
  const enter = anim('.stage');
  assert.deepEqual([enter.name, enter.infinite, enter.fill], ['enter', false, 'backwards'], 'one way in, once');
  assert.doesNotMatch(html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0], /<canvas|<style|<animate/, 'nothing inside her starts again on its own');
  for (const [sel, name] of [['.win-logo', 'bob'], ['.eye', 'blink']]) {
    const loop = anim(sel);
    assert.deepEqual([loop.name, loop.infinite], [name, true], sel);
    const frame = (stop) => keyframes(name).find(({ at }) => at.includes(stop))?.decls;
    assert.ok(frame(0), `${name} says where it starts`);
    assert.deepEqual(frame(100), frame(0), `${name} ends where it starts, so she never jumps`);
  }
});

test('John 2026-12-24, nothing glitches: the seal photos draw again when the notes window comes back', () => {
  assert.match(js, /stateMachine: 'Clipping', drawingOptions: 'alwaysDraw' \}/);
});

test('John 2026-12-24, nothing glitches: a tap never rewinds a room Belfy who is still moving, and never makes the one who came close to you jump back', () => {
  assert.match(js, /const ACTS = \['nudge', 'hello', 'lookout'\];/);
  assert.match(js, /if \(act\.playState === 'finished' && ACTS\.includes\(act\.animationName\)\) act\.currentTime = 0;/);
});

test('John 2026-12-24, nothing glitches: a double click opens a photo and leaves it open, and the window has its full size before the photo loads', () => {
  const photo = node({ closed: 0, close() { this.closed++; } });
  boot({ lists: { dialog: [photo] } });
  photo.fire('pointerdown', { target: photo });
  photo.fire('click', { target: photo, detail: 2 });
  assert.equal(photo.closed, 0, 'the second press of a double click lands on the dim and does nothing');
  const photos = [...html.matchAll(/<dialog class="window photo"[^]*?<img ([^>]*)>/g)].map((m) => m[1]);
  assert.equal(photos.length, 5);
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

test('John 2026-12-24, nothing glitches: torn tape goes away with the taped photos, so a laptop never shows any', () => {
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  for (const sel of ['.win-founder .stick', '.scrap']) assert.equal(declared(sel, desk).display, 'none', sel);
});
