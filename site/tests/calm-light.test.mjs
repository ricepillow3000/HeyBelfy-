import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { css, blocks, outsideMedia } from './source.mjs';
import { declared, declaredAt, strays } from './css.mjs';
import { readPng } from './png.mjs';
import { logo } from './colour.mjs';

const SEA = '6086f2', EDGE = '4956d7', PERI = '87a0ff', ICY = 'cfe2fa';
const edge = readPng('img/edge.png');
const row = (y) => Array.from({ length: edge.w }, (_, x) => edge.at(x, y));
const share = (y, colour) => row(y).filter((c) => c === colour).length / edge.w;

test('the hero and the last band keep the logo light map in pixel dither, wide on landscape and tall on portrait', () => {
  for (const sel of ['.hero', '.join']) {
    const d = declared(sel, outsideMedia);
    assert.equal(d['background-color'], 'var(--sea)', `${sel} sits on the bubble blue`);
    assert.equal(d['image-rendering'], 'pixelated', `${sel} draws crisp squares`);
    assert.equal(d['background-size'], '150% 150%', 'zoomed in, so the dark rim of the map falls off the screen and every word sits on the bright middle: ink on it measures 4.5 to 1 or more');
    assert.equal(d['background-position'], 'center');
    assert.equal(d['background-repeat'], 'no-repeat');
    assert.match(d['background-image'], /img\/light-wide\.png/);
    assert.equal(d.position, 'relative');
  }
  const portrait = blocks(css, '@media (orientation:portrait)').join(' ');
  assert.match(portrait, /\.hero,\.join\{background-image:url\(img\/light-tall\.png\);background-size:210% auto\}/);
  assert.doesNotMatch(css, /body::before/, 'the page is no longer one long dither');
  assert.equal(declared('body', outsideMedia)['background-image'], undefined);
});

test('the middle sections are calm ice, flat and plain', () => {
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel).background, 'var(--icy)', `${sel} is ice`);
    assert.equal(declared(sel)['background-image'], undefined);
  }
});

test('one small dither edge, built from the logo colours, steps from the blue down to the ice, and it sits where the sections meet', () => {
  assert.ok(edge.w >= 16 && edge.h >= 4 && edge.h <= 6, `${edge.w}x${edge.h}`);
  assert.ok(statSync(new URL('../img/edge.png', import.meta.url)).size < 2000, 'a few hundred bytes');
  const colours = new Set(Array.from({ length: edge.h }, (_, y) => row(y)).flat());
  for (const c of colours) assert.ok(c in logo, `${c} is a logo colour`);
  assert.ok(share(0, EDGE) >= 0.9, 'the top row matches the dark rim of the light map');
  assert.ok(share(edge.h - 1, ICY) >= 0.9, 'the bottom row is the ice');
  for (let y = 1; y < edge.h; y++) {
    const dark = (r) => row(r).filter((c) => c === EDGE || c === SEA).length;
    assert.ok(dark(y) <= dark(y - 1), `row ${y} is no darker than the row above`);
  }
  const mixed = Array.from({ length: edge.h }, (_, y) => new Set(row(y)).size).filter((n) => n > 1).length;
  assert.ok(mixed >= 3, 'dither rows, not flat stripes');
  const down = declared('.meet::before');
  assert.equal(down['background-image'], 'url(img/edge.png)');
  assert.equal(down['image-rendering'], 'pixelated');
  assert.equal(down.height, '1.5rem', 'a 24px dither band');
  assert.equal(down['background-size'], 'auto 100%');
  const up = declared('.join::before');
  assert.equal(up['background-image'], 'url(img/edge.png)');
  assert.equal(up.scale, '1 -1', 'the same edge flipped, so the ice steps back up to blue');
  assert.deepEqual(strays(), [], 'no smooth gradient outside windows, title bars and the taskbar');
});

test('words on the light map are ink, so they pass 4.5 to 1 on the blue', async () => {
  const { resolve, ratio } = await import('./colour.mjs');
  for (const sel of ['.hero-copy', '.join']) {
    assert.equal(declared(sel).color, 'var(--ink)', `${sel} words are ink`);
  }
  for (const bg of ['sea', 'peri']) assert.ok(ratio(resolve('var(--ink)'), resolve(`var(--${bg})`)) >= 4.5, `ink on ${bg}`);
  assert.equal(declaredAt('.hero', 90)['min-height'], '0', 'from a tablet up the hero is exactly as tall as its content, so there is no empty blue under the pills');
  assert.equal(PERI.length, 6);
});
