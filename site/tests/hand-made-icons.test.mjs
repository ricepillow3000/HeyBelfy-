import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html } from './source.mjs';
import { declared } from './css.mjs';

const palette = new Set([...Object.values(declared(':root')), '#141C33', '#FFFFFF'].map((v) => v.toLowerCase()));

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

test('each start menu icon uses only the cozy page colours, plus the dark line and white all the pixel art is drawn with (John 2026-12-23: cozy, not bright pink)', () => {
  for (const icon of icons) {
    const fills = new Set([...icon.matchAll(/fill="(#[0-9A-Fa-f]{6})"/g)].map((m) => m[1].toLowerCase()));
    for (const f of fills) assert.ok(palette.has(f), `${f} is a page colour`);
    assert.ok(fills.size >= 2, 'ink outline plus at least one more colour');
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
