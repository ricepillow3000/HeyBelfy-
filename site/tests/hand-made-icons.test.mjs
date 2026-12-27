import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html } from './source.mjs';

const NAMES = ['updates', 'problem', 'fix', 'so-far', 'alarm', 'who', 'ask', 'notes'];
const PAINTS = ['#000000', '#00207C', '#0049F8', '#008080', '#1F8F2F', '#6B3F1F', '#781A0B', '#808080', '#8FC4FF', '#8FE0E0', '#A08000', '#C0C0C0', '#EE3D1F', '#FFB0A0', '#FFCFA0', '#FFE84A', '#FFF7C8', '#FFFFFF'];
const read = (f) => readFileSync(new URL(`../img/${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');

const menu = html.match(/<div class="start-menu"[\s\S]*?<\/ul>/)[0];
const icons = NAMES.map((n) => read(`menu-${n}.svg`));
const TOYS = ['pc', 'mine', 'floppy', 'bin'];
const TOY_PAINTS = ['#000000', '#008A8A', '#0B3A3C', '#167A1E', '#262626', '#3BB53A', '#3FA6A6', '#5F5F5F', '#808080', '#8C1010', '#8FE0E0', '#A0A0A0', '#B4AE93', '#B4CFE8', '#C3C3C3', '#D8201C', '#E0DDCF', '#FFFFFF'];
const toys = TOYS.map((n) => read(`toy-${n}.svg`));

test('the start menu icons are my own pixel art: John 2026-12-27, a small icon on every row like Nostalgia, eight grids of 24 drawn square by square, never a stock icon path', () => {
  assert.deepEqual([...menu.matchAll(/<a [^>]*><img src="img\/menu-([\w-]+)\.svg" width="24" height="24" alt="" decoding="async"><span>/g)].map((m) => m[1]), NAMES);
  assert.equal([...menu.matchAll(/<a /g)].length, NAMES.length, 'no row goes without one');
  assert.doesNotMatch(menu, /<svg/, 'the old flat drawings are gone');
  for (const [i, icon] of icons.entries()) {
    assert.match(icon, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" viewBox="0 0 24 24" shape-rendering="crispEdges">(?:<path fill="#[0-9A-F]{6}" d="(?:M\d+ \d+h\d+v1h-\d+z)+"\/>)+<\/svg>\n$/, `${NAMES[i]} is one dot high strips only, no stock outline`);
    assert.ok(icon.match(/M\d/g).length >= 12, 'built from many small squares');
  }
});

test('each start menu icon uses only one small Win98 paint box, with a black line and at least three more colours (John 2026-12-27: like Nostalgia, not the page pink)', () => {
  const used = new Set();
  for (const [i, icon] of icons.entries()) {
    const fills = new Set(icon.match(/#[0-9A-F]{6}/g));
    for (const f of fills) assert.ok(PAINTS.includes(f), `${f} in ${NAMES[i]} is in the paint box`);
    assert.ok(fills.has('#000000') && fills.size >= 4, `${NAMES[i]} has a black line and three more colours`);
    for (const f of fills) used.add(f);
  }
  assert.deepEqual([...used].sort(), [...PAINTS].sort(), 'no spare paint in the box');
});

test('John 2026-12-27: the four toys under the stickers are my own pixel art too, grids of 32 drawn square by square like Windows 98, from one small paint box', () => {
  const used = new Set();
  for (const [i, toy] of toys.entries()) {
    assert.match(toy, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" viewBox="0 0 32 32" shape-rendering="crispEdges">(?:<path fill="#[0-9A-F]{6}" d="(?:M\d+ \d+h\d+v1h-\d+z)+"\/>)+<\/svg>\n$/, `${TOYS[i]} is one dot high strips only, no stock outline`);
    assert.ok(toy.match(/M\d/g).length >= 12, 'built from many small squares');
    const fills = new Set(toy.match(/#[0-9A-F]{6}/g));
    for (const f of fills) assert.ok(TOY_PAINTS.includes(f), `${f} in ${TOYS[i]} is in the paint box`);
    assert.ok(fills.has('#000000') && fills.size >= 4, `${TOYS[i]} has a black line and three more colours`);
    for (const f of fills) used.add(f);
  }
  assert.deepEqual([...used].sort(), TOY_PAINTS, 'no spare paint in the box');
});

test('the eight menu icons, the six on the bar and the four toys are eighteen different pictures', () => {
  const bar = [...html.matchAll(/src="img\/(bar-[\w-]+\.svg)"/g)].map((m) => read(m[1]));
  assert.equal(bar.length, 6);
  assert.equal(new Set([...icons, ...bar, ...toys]).size, 18);
});

test('no stock icon set is left: the pixelarticons licence file and its credit are gone', () => {
  assert.equal(existsSync(new URL('../licenses/pixelarticons.txt', import.meta.url)), false);
  assert.doesNotMatch(html, /pixelarticons|Gerrit Halfmann/i);
  assert.match(html, /pixel art:? [^<]*drawn|drawn[^<]*pixel/i, 'the credits say the pixel art is hand drawn');
});
