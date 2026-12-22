import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, motion } from './source.mjs';
import { anim, declared, keyframes } from './css.mjs';

const seconds = (sel) => anim(sel).ms / 1000;

test('John 2026-12-22, "elevate this": a window opens like Win98, an outline grows from its title bar to full size in a few quick steps, then the window is there', () => {
  const zoom = anim('.js-reveal .reveal.in::before');
  assert.equal(zoom.name, 'zoom');
  assert.ok(zoom.ms >= 100 && zoom.ms <= 200, `the zoom takes ${zoom.ms}ms, quick like the real thing`);
  assert.match(zoom.steps ?? '', /^steps\([3-6]\)$/, 'it jumps in steps like an old screen, never a smooth ease');
  assert.equal(zoom.infinite, false);
  const frame = declared('.js-reveal .reveal.in::before', motion);
  assert.match(frame.border ?? '', /^2px solid var\(--ink\)$/, 'a plain outline, the window is not drawn yet');
  assert.equal(frame['pointer-events'], 'none', 'the outline never eats a tap');
  assert.equal(frame.visibility, 'hidden', 'and it is gone once the zoom ends');
  assert.doesNotMatch(frame.animation, /\d+\s*$|forwards|both/, 'plays once and leaves nothing behind');
  const [from] = keyframes('zoom');
  assert.match(from.decls.inset, /^0 \d+% calc\(100% - [\d.]+rem\)$/, 'it starts as a small strip at the top, where the title bar is');
  assert.equal(from.decls.visibility, 'visible');
});

test('the window waits under its desk coloured cover for exactly the zoom, then shows in one jump, and taps reach it all along', () => {
  const cover = anim('.js-reveal .reveal.in::after');
  assert.equal(cover.ms, anim('.js-reveal .reveal.in::before').ms, 'the cover lifts the moment the outline is full size');
  assert.equal(cover.steps, 'steps(1,end)', 'no slow wipe any more, it just appears');
  assert.equal(cover.fill, 'forwards');
  assert.equal(declared('.js-reveal .reveal.in::after', motion)['pointer-events'], 'none');
});

test('a focused or linked window skips the zoom too', () => {
  for (const how of [':focus-within', ':target']) {
    for (const part of ['::before', '::after']) assert.equal(declared(`.js-reveal .reveal${how}${part}`, motion).display, 'none', `${how}${part}`);
  }
});

test('pressing a title bar button pushes it in like a real Win98 button, for everyone, and it stays a quiet picture for screen readers', () => {
  const press = declared('.window-bar i:active');
  assert.equal(press['box-shadow'], 'var(--bevel-in)', 'the bevel flips to sunken');
  assert.equal(press.padding, '2px 0 0 2px', 'and the glyph nudges 1px down and right');
  assert.equal(declared('.window-bar i:active', motion)['box-shadow'], undefined, 'a press is not motion, so reduced motion keeps it');
  const buttons = html.match(/<div class="window-bar"[^>]*>.*?<\/div>/g).flatMap((bar) => bar.match(/<i[^>]*>/g) ?? []);
  assert.ok(buttons.length >= 12);
  for (const b of buttons) assert.equal(b, '<i aria-hidden="true">', 'still decoration, never a fake button');
});

test('the zoom and the press add no new loop and no blur', () => {
  assert.doesNotMatch(keyframes('zoom').map((k) => JSON.stringify(k.decls)).join(), /blur|opacity/);
  assert.ok(seconds('.js-reveal .reveal.in::before') < 0.3);
});
