import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks, css, html, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const hero = sections().find((s) => s.cls === 'hero').html;

test('the hero shows no progress bar and no download line', () => {
  assert.doesNotMatch(html, /class="dl"|\.dl\b/);
  assert.doesNotMatch(hero, /pixel-note/);
});

test('John 2026-12-25: the matterhorn is a small stamp beside Belfy, a sprite of 32 to 72px drawn on whole pixel steps, so its pixels are all the same size', () => {
  for (const rem of [23.4, 60, 90]) {
    const wide = parseFloat(declaredAt('.mountain svg', rem).width) * 16;
    assert.ok(wide >= 32 && wide <= 72, `${rem}rem: ${wide}px`);
    assert.equal(wide % 16, 0, `${rem}rem: 16 art pixels in ${wide}px is ${wide / 16} screen pixels each`);
  }
});

test('John 2026-12-25: Belfy is the star: her bubble shrinks with the height, so the email stays above the taskbar, and on a tablet with the width too, so her pals stay on the screen', () => {
  assert.equal(declared('.hero', desk)['--belfy'], 'clamp(8rem,calc(100svh - 30.25rem),23rem)');
  assert.equal(declaredAt('.hero', 60)['--belfy'], 'clamp(9rem,calc(100svh - 35rem),min(19rem,33vw))');
  for (const rem of [23.4, 60, 90]) {
    assert.equal(declaredAt('.stage', rem).width, 'var(--belfy)');
    assert.equal(declaredAt('.win-logo', rem).width, '100%');
  }
});

test('the hero order is one clean line: headline, line, Belfy, then the form, each one row after the other', () => {
  const row = (sel) => parseInt(declaredAt(sel, 23.4)['grid-area'], 10);
  assert.deepEqual(['.hero-copy h1', '.hero-copy .lede', '.stage', '.hero-copy .waitlist'].map(row), [1, 2, 3, 4]);
  assert.equal(declaredAt('.hero', 90).display, 'grid');
});
