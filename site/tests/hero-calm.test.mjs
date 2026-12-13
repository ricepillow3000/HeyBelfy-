import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, sections } from './source.mjs';
import { declaredAt } from './css.mjs';
import { readPng } from './png.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;
const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const maps = { wide: readPng('img/light-wide.png'), tall: readPng('img/light-tall.png') };
const SEA = '6086f2';

const blobs = (m, [u0, u1, v0, v1]) => {
  const seen = new Set();
  let n = 0;
  for (let y = Math.round(v0 * m.h); y < Math.round(v1 * m.h); y++) for (let x = Math.round(u0 * m.w); x < Math.round(u1 * m.w); x++) {
    if (m.at(x, y) === SEA || seen.has(`${x},${y}`)) continue;
    n++;
    const todo = [[x, y]];
    seen.add(`${x},${y}`);
    while (todo.length) {
      const [a, b] = todo.pop();
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) {
        const [i, j] = [a + dx, b + dy];
        if (i >= 0 && j >= 0 && i < m.w && j < m.h && !seen.has(`${i},${j}`) && m.at(i, j) !== SEA) { seen.add(`${i},${j}`); todo.push([i, j]); }
      }
    }
  }
  return n;
};

test('the hero light is calm sea blue: few separate patches in the part you see, none to speak of in the middle, no scattered pale blotches', () => {
  for (const [name, m] of Object.entries(maps)) {
    assert.ok(blobs(m, [0.2, 0.8, 0.2, 0.8]) <= 50, `${name}: ${blobs(m, [0.2, 0.8, 0.2, 0.8])} separate patches in the visible part`);
    assert.ok(blobs(m, [0.3, 0.7, 0.3, 0.7]) <= 8, `${name}: ${blobs(m, [0.3, 0.7, 0.3, 0.7])} patches in the middle`);
  }
});

test('the hero shows no progress bar: the mono line stays, the bar is gone', () => {
  assert.doesNotMatch(html, /class="dl"|\.dl\b/);
  assert.match(html, /class="pixel-note"[^>]*>[^<]*still on her way[^<]*join[^<]*first/);
  assert.doesNotMatch(hero, /pixel-note/);
});

test('the matterhorn and the Nokia are drawn in the phone proportions on a laptop, and bigger', () => {
  const hero80 = declaredAt('.hero', 90);
  assert.deepEqual([hero80['--tw'], hero80['--th']], ['calc(var(--belfy) * .79)', 'calc(var(--belfy) * .62)']);
  assert.equal(declaredAt('.mountain svg', 90).width, 'calc(var(--tw) * .43)', 'the picture fills the tile like on the phone');
  assert.equal(declaredAt('.nokia svg', 90).width, 'calc(var(--tw) * .39)');
});

test('Belfy is bigger, she is the star: up to 26.25rem on a laptop, shrinking with the height so the fine print stays above the taskbar and with the width so both tiles stay on the screen, and 16rem on a tablet', () => {
  const hero = declaredAt('.hero', 90);
  assert.equal(hero['--belfy'], 'clamp(9rem,calc((100svh - 24.6rem - 2.04 * var(--f)) / 1.1),min(26.25rem,calc((100vw - 4rem) / 3.14)))');
  assert.equal(hero['--f'], 'clamp(3rem,min(6.667vw,calc(20svh - 6.5rem)),7rem)');
  assert.equal(declaredAt('.stage', 90).width, 'var(--belfy)');
  assert.equal(declaredAt('.win-logo', 90).width, '100%');
  const belfy = (w, h) => { const f = Math.min(Math.max(48, Math.min(w * 0.06667, h * 0.2 - 104)), 112); return Math.min(420, Math.max(144, (h - 394 - 2.04 * f) / 1.1)); };
  assert.ok(belfy(1440, 900) >= 310 && belfy(1280, 800) >= 262 && belfy(1920, 1080) >= 400 && belfy(1280, 720) >= 205 && belfy(1366, 768) >= 245, 'about 320 at 1440, 267 at 1280x800, 210 on a 720 tall screen and 250 on 768');
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
});

test('the hero order is one clean line: headline, line, Belfy, then the form, each one step after the other', () => {
  const order = (sel) => Number(declaredAt(sel, 23.4).order);
  const seq = ['.hero-copy .eyebrow', '.hero-copy h1', '.hero-copy .lede', '.stage', '.hero-copy .waitlist'].map(order);
  assert.deepEqual(seq, [1, 2, 3, 4, 5]);
  assert.equal(declaredAt('.hero', 90).display, 'grid');
});
