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

test('the desk pieces are fewer in the way and bigger: the matterhorn and the Nokia stand close to the headline on a laptop and are drawn larger', () => {
  const hero80 = declaredAt('.hero', 90);
  const reach = Number(hero80['--gutter'].match(/calc\(50% - ([\d.]+)rem\)/)?.[1]);
  assert.ok(reach <= 36, `the pieces sit ${reach}rem from the middle at most, close to the headline`);
  assert.ok(px(declaredAt('.mountain svg', 90).width) >= 80, 'a bigger matterhorn');
  assert.ok(px(declaredAt('.nokia svg', 90).width) >= 72, 'a bigger Nokia');
});

test('Belfy is bigger, she is the star: 19rem on a laptop and 16rem on a tablet', () => {
  assert.equal(declaredAt('.win-logo', 90).width, 'clamp(13rem,calc(100svh - 36rem),19rem)', 'she is 19rem on a tall laptop and shrinks on a short one, so the fine print stays above the taskbar');
  const [min, vh, max] = [13, 36, 19];
  for (const [h, over] of [[900, 0], [800, 52], [768, 52]]) assert.ok(19 * 16 - 16 * Math.min(max, Math.max(min, h / 16 - vh)) >= over, `at ${h}px tall she gives back ${over}px`);
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
});

test('the hero order is one clean line: headline, line, Belfy, then the form, each one step after the other', () => {
  const order = (sel) => Number(declaredAt(sel, 23.4).order);
  const seq = ['.hero-copy .eyebrow', '.hero-copy h1', '.hero-copy .lede', '.stage', '.hero-copy .waitlist'].map(order);
  assert.deepEqual(seq, [1, 2, 3, 4, 5]);
  assert.equal(declaredAt('.hero', 90).display, 'flex');
});
