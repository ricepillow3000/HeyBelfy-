import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { decodePng } from './png.mjs';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const fills = (svg) => [...new Set([...svg.matchAll(/#([0-9a-f]{3,8})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase()))];
const logo = fills(read('../brand/belfy-logo.svg'));
const BLUE = '6086f2';
const PAGES = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'];
const boxes = (svg, ink) => [...svg.matchAll(new RegExp(`<path fill="${ink}"[^>]* d="([^"]+)"`, 'g'))].map((m) => {
  const n = m[1].match(/-?\d+(?:\.\d+)?/g).map(Number);
  const xs = n.filter((_, i) => i % 2 === 0);
  const ys = n.filter((_, i) => i % 2);
  return { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
});

for (const [name, heavy] of [['favicon.svg', 8192], ['belfy-small.svg', 8896]]) test(`John 2026-12-27: ${name} is his seal, drawn in the same colours as his big one, light to load and safe`, () => {
  const svg = read(`img/${name}`);
  const [, , wide, tall] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  assert.equal(wide, tall, 'square, so it is never squashed');
  assert.ok(svg.length < heavy, `too heavy: ${svg.length}`);
  assert.ok(!/<script/i.test(svg) && !/href/i.test(svg), 'no script and no href');
  assert.deepEqual(logo.sort(), ['141c33', 'a9b4ee', 'ff9db8', 'ffffff'], 'the big one was read');
  assert.deepEqual(fills(svg).filter((h) => !logo.includes(h)), name === 'favicon.svg' ? [BLUE] : [], 'colour outside his drawing');
  for (const part of ['#141C33', '#FFFFFF', '#FF9DB8']) assert.ok(svg.includes(`fill="${part}"`), `${part} lines, body and cheeks`);
  assert.ok([...svg.matchAll(/<path\b/g)].length > 5, 'looks empty');
  assert.doesNotMatch(svg, /crispEdges/, 'his pen lines stay smooth');
});

test('John 2026-12-27: the tab icon is his seal\'s face on the same blue as his word logo, so she shows on a light tab and a dark one, on every page', () => {
  const svg = read('img/favicon.svg');
  const [x, y, wide, tall] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  const back = svg.match(/<svg[^>]*><rect ([^>]*)\/>/)[1];
  const at = (k) => Number(back.match(new RegExp(`(?:^|\\s)${k}="([^"]*)"`))?.[1] ?? 0);
  assert.deepEqual([at('x'), at('y'), at('width'), at('height')], [x, y, wide, tall], 'the square fills the whole icon');
  assert.match(back, /fill="#6086F2"/);
  assert.match(read('img/wordmark.svg'), /fill="#6086F2"/);
  for (const page of PAGES) {
    assert.match(read(page), /<link rel="icon" href="\/?img\/favicon\.svg" type="image\/svg\+xml">/, page);
  }
});

test('John 2026-12-27, his drawing is the logo: her whole face fits in the tab icon, nothing is cut off, and her eyes still show at 16 pixels', () => {
  const svg = read('img/favicon.svg');
  const [x, y, side] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  const all = ['#FFFFFF', '#141C33', '#FF9DB8'].flatMap((ink) => boxes(svg, ink));
  for (const b of all) assert.ok(b.left >= x && b.top >= y && b.right <= x + side && b.bottom <= y + side, `cut off: ${JSON.stringify(b)}`);
  const [face] = boxes(svg, '#FFFFFF');
  assert.ok((face.right - face.left) / side > 0.85, 'her face fills the icon');
  const px = 16 / side;
  const eyes = boxes(svg, '#141C33').filter((b) => (b.bottom - b.top) * px >= 3 && (b.right - b.left) * px < 5);
  assert.equal(eyes.length, 2, 'two eyes, each at least 3 pixels tall');
  assert.doesNotMatch(svg, /#A9B4EE/, 'just her face, no bubble');
});

test('John 2026-12-27: a phone that saves the page to its home screen gets the same face, 180 by 180 on solid blue with no see-through parts', () => {
  const file = readFileSync(new URL('../img/apple-touch-icon.png', import.meta.url));
  const png = decodePng(file);
  assert.deepEqual([png.w, png.h, png.depth, png.kind], [180, 180, 8, 2], 'kind 2 is plain colour with no see-through');
  assert.ok(file.length < 16384, `${file.length} bytes`);
  for (const [x, y] of [[0, 0], [179, 0], [0, 179], [179, 179]]) assert.equal(png.at(x, y), BLUE);
  for (const page of PAGES) assert.match(read(page), /<link rel="apple-touch-icon" href="img\/apple-touch-icon\.png">/, page);
});

test('the bar pictures are pixel art, so every line sits on a whole pixel and stays crisp', () => {
  for (const name of ['start', 'globe', 'mail', 'notes', 'dish', 'calendar']) {
    const shapes = [...read(`img/bar-${name}.svg`).matchAll(/ d="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(shapes.length > 0, `${name} looks empty`);
    for (const d of shapes) assert.match(d, /^(?:[Mhvz]|-?\d+|\s)+$/, `${name}: ${d} is not on whole pixels`);
  }
});
