import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html } from './source.mjs';
import { logo } from './colour.mjs';

const menu = html.match(/<div class="start-menu"[\s\S]*?<\/ul>/)[0];
const icons = [...menu.matchAll(/<svg class="px-icon"[\s\S]*?<\/svg>/g)].map((m) => m[0]);

test('the start menu icons are my own pixel art: three grids drawn square by square, never a stock icon path', () => {
  assert.equal(icons.length, 3);
  for (const icon of icons) {
    assert.match(icon, /shape-rendering="crispEdges"/);
    assert.match(icon, /aria-hidden="true"/);
    assert.ok((icon.match(/<rect/g) || []).length >= 12, 'built from many small squares');
    assert.doesNotMatch(icon, /<path/, 'no stock outline paths');
    assert.ok(/viewBox="0 0 1[0-6] \d+"/.test(icon), 'a small grid scaled up, so the pixels show');
  }
});

test('each start menu icon uses the logo colours only, more than just ink, so they read as drawn in the logo palette', () => {
  for (const icon of icons) {
    const fills = new Set([...icon.matchAll(/fill="#([0-9A-Fa-f]{6})"/g)].map((m) => m[1].toLowerCase()));
    for (const f of fills) assert.ok(f in logo, `#${f} is a logo colour`);
    assert.ok(fills.size >= 2, 'ink outline plus at least one more logo colour');
  }
});

test('the three icons are different pictures', () => {
  assert.equal(new Set(icons).size, 3);
});

test('no stock icon set is left: the pixelarticons licence file and its credit are gone', () => {
  assert.equal(existsSync(new URL('../licenses/pixelarticons.txt', import.meta.url)), false);
  assert.doesNotMatch(html, /pixelarticons|Gerrit Halfmann/i);
  assert.match(html, /pixel art:? [^<]*drawn|drawn[^<]*pixel/i, 'the credits say the pixel art is hand drawn');
});
