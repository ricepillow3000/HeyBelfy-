import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const fills = (svg) => [...new Set([...svg.matchAll(/#([0-9a-f]{3,8})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase()))];
const logo = fills(read('../brand/belfy-logo.svg'));

for (const [name, heavy] of [['favicon.svg', 8192], ['belfy-small.svg', 9216]]) test(`John 2026-12-27: ${name} is his seal, drawn in the same colours as his big one, light to load and safe`, () => {
  const svg = read(`img/${name}`);
  const [, , wide, tall] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  assert.equal(wide, tall, 'square, so it is never squashed');
  assert.ok(svg.length < heavy, `too heavy: ${svg.length}`);
  assert.ok(!/<script/i.test(svg) && !/href/i.test(svg), 'no script and no href');
  assert.deepEqual(logo.sort(), ['141c33', 'a9b4ee', 'ff9db8', 'ffffff'], 'the big one was read');
  assert.deepEqual(fills(svg).filter((h) => !logo.includes(h)), [], 'colour outside his drawing');
  for (const part of ['#141C33', '#FFFFFF', '#FF9DB8']) assert.ok(svg.includes(`fill="${part}"`), `${part} lines, body and cheeks`);
  assert.ok([...svg.matchAll(/<path\b/g)].length > 5, 'looks empty');
  assert.doesNotMatch(svg, /crispEdges/, 'his pen lines stay smooth');
});

test('John 2026-12-27: the tab icon is his seal on her own lavender square, so she shows on a light tab and a dark one, on every page', () => {
  const svg = read('img/favicon.svg');
  const [x, y, wide, tall] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  const back = svg.match(/<svg[^>]*><rect ([^>]*)\/>/)[1];
  const at = (k) => Number(back.match(new RegExp(`(?:^|\\s)${k}="([^"]*)"`))?.[1] ?? 0);
  assert.deepEqual([at('x'), at('y'), at('width'), at('height')], [x, y, wide, tall], 'the square fills the whole icon');
  assert.match(back, /fill="#A9B4EE"/);
  for (const page of ['index.html', 'privacy.html', 'terms.html', 'confirm.html']) {
    assert.match(read(page), /<link rel="icon" href="\/?img\/favicon\.svg" type="image\/svg\+xml">/, page);
  }
});

test('the bar pictures are pixel art, so every line sits on a whole pixel and stays crisp', () => {
  for (const name of ['start', 'globe', 'mail', 'notes', 'dish', 'calendar']) {
    const shapes = [...read(`img/bar-${name}.svg`).matchAll(/ d="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(shapes.length > 0, `${name} looks empty`);
    for (const d of shapes) assert.match(d, /^(?:[Mhvz]|-?\d+|\s)+$/, `${name}: ${d} is not on whole pixels`);
  }
});
