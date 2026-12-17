import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, sections } from './source.mjs';
import { declaredAt } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;

test('the hero shows no progress bar and no download line', () => {
  assert.doesNotMatch(html, /class="dl"|\.dl\b/);
  assert.doesNotMatch(hero, /pixel-note/);
});

test('the matterhorn and the Nokia are small sprites: 64 to 72px on a tablet or laptop, 46 to 54px on a phone, drawn on whole pixel steps', () => {
  assert.equal(declaredAt('.mountain svg', 90).width, '4rem', 'four screen pixels to each art pixel');
  assert.equal(declaredAt('.nokia svg', 90).height, '4.3125rem');
  assert.equal(declaredAt('.mountain svg', 23.4).width, '3rem', 'three to each on a phone');
  assert.equal(declaredAt('.nokia svg', 23.4).height, '2.875rem');
});

test('Belfy is bigger, she is the star: up to 26.25rem on a laptop, shrinking with the height so the fine print stays above the taskbar and with the width so both tiles stay on the screen, and 16rem on a tablet', () => {
  const hero = declaredAt('.hero', 90);
  assert.equal(hero['--belfy'], 'clamp(9rem,calc((var(--vh,100svh) - 24.6rem - 2.04 * var(--f)) / 1.1),min(26.25rem,calc((100vw - 4rem) / 3.14)))');
  assert.equal(hero['--f'], 'clamp(3rem,min(6.667vw,calc(var(--vh,100svh) * .2 - 6.5rem)),7rem)');
  assert.equal(declaredAt('.stage', 90).width, 'var(--belfy)');
  assert.equal(declaredAt('.win-logo', 90).width, '100%');
  const belfy = (w, h) => { const f = Math.min(Math.max(48, Math.min(w * 0.06667, h * 0.2 - 104)), 112); return Math.min(420, Math.max(144, (h - 394 - 2.04 * f) / 1.1)); };
  assert.ok(belfy(1440, 900) >= 310 && belfy(1280, 800) >= 262 && belfy(1920, 1080) >= 400 && belfy(1280, 720) >= 205 && belfy(1366, 768) >= 245, 'about 320 at 1440, 267 at 1280x800, 210 on a 720 tall screen and 250 on 768');
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
});

test('the hero order is one clean line: headline, line, Belfy, then the form, each one step after the other', () => {
  const order = (sel) => Number(declaredAt(sel, 23.4).order);
  const seq = ['.hero-copy h1', '.hero-copy .lede', '.stage', '.hero-copy .waitlist'].map(order);
  assert.deepEqual(seq, [2, 3, 4, 5]);
  assert.equal(declaredAt('.hero', 90).display, 'grid');
});
