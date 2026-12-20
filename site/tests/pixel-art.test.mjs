import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, statSync } from 'node:fs';

const dir = new URL('../img/', import.meta.url);
const files = ['favicon.svg', 'belfy-pixel.svg', 'room-bed.svg', 'room-desk.svg', 'room-shelf.svg', 'room-door.svg'];
const palette = ['120c9e', '23207a', '6086f2', '4956d7', '87a0ff', 'cfe2fa', 'ff9db8', '141c33', 'ffffff'];

for (const name of files) {
  test(`${name} is crisp pixel art in the logo colours`, () => {
    const path = new URL(name, dir);
    assert.ok(existsSync(path), `${name} is missing`);
    const svg = readFileSync(path, 'utf8');
    assert.ok(statSync(path).size < 8192, `${name} is 8 KB or more`);
    assert.match(svg, /shape-rendering="crispEdges"/, 'needs crispEdges');
    assert.ok(!/<script/i.test(svg) && !/href/i.test(svg), 'no script and no href');
    const hexes = [...svg.matchAll(/#([0-9a-f]{3,8})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
    assert.deepEqual([...new Set(hexes.filter((h) => !palette.includes(h)))], [], 'colour outside the logo palette');
    const rects = [...svg.matchAll(/<rect\b[^>]*>/g)].map((m) => m[0]);
    assert.ok(rects.length > 20, 'looks empty');
    for (const r of rects) {
      for (const [, k, v] of r.matchAll(/\b(x|y|width|height)="([^"]*)"/g)) {
        assert.match(v, /^\d+$/, `${k}="${v}" is not a whole number`);
      }
    }
    assert.match(svg, /viewBox="0 0 \d+ \d+"/, 'needs a viewBox');
  });
}

test('the tab icon is pixel Belfy on a 16 grid, so it stays sharp at 16 and 32px, on every page', () => {
  const svg = readFileSync(new URL('favicon.svg', dir), 'utf8');
  assert.match(svg, /viewBox="0 0 16 16"/);
  for (const part of ['#141C33', '#FFFFFF', '#FF9DB8', '#CFE2FA']) assert.ok(svg.includes(`fill="${part}"`), `${part} outline, body, cheeks and belly`);
  for (const page of ['index.html', 'privacy.html', 'terms.html']) {
    assert.match(readFileSync(new URL(`../${page}`, dir), 'utf8'), /<link rel="icon" href="img\/favicon\.svg" type="image\/svg\+xml">/, page);
  }
});
