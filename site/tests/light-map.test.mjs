import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { readPng } from './png.mjs';
import { logo } from './colour.mjs';

const PALETTE = new Set(Object.keys(logo));
const SEA = '6086f2', PERI = '87a0ff', EDGE = '4956d7', INDIGO = '120c9e';

const maps = { wide: readPng('img/light-wide.png'), tall: readPng('img/light-tall.png') };
const grid = (m) => Array.from({ length: m.h }, (_, y) => Array.from({ length: m.w }, (_, x) => m.at(x, y)));
const share = (m, colour) => grid(m).flat().filter((c) => c === colour).length / (m.w * m.h);
const around = (m, fx, fy) => m.at(Math.round(fx * (m.w - 1)), Math.round(fy * (m.h - 1)));

test('the page light is two small pixel pictures, wide and tall, in logo colours only', () => {
  assert.deepEqual([maps.wide.w, maps.wide.h, maps.tall.w, maps.tall.h], [240, 135, 135, 240]);
  for (const [name, m] of Object.entries(maps)) {
    assert.ok(statSync(new URL(`../img/light-${name}.png`, import.meta.url)).size < 12_000, `${name} stays under 12 KB`);
    const bad = [...new Set(grid(m).flat())].filter((c) => !PALETTE.has(c));
    assert.deepEqual(bad, [], `${name} uses only the nine logo colours`);
  }
});

test('both pictures read like the logo bubble: sea in the middle, periwinkle top left, and light sea all the way to every edge and corner, so the bend never pulls a dark block in', () => {
  for (const [name, m] of Object.entries(maps)) {
    assert.equal(around(m, 0.5, 0.5), SEA, `${name} centre`);
    assert.equal(around(m, 0.2, 0.22), PERI, `${name} top left`);
    for (const y of [0.25, 0.5, 0.75]) assert.notEqual(around(m, 0.99, y), EDGE, `${name} right edge at ${y} is light`);
    for (const y of [0.6, 0.65, 0.7]) assert.notEqual(around(m, 0.01, y), EDGE, `${name} left edge at ${y} is light`);
    assert.notEqual(around(m, 0.5, 0.99), EDGE, `${name} bottom middle is light`);
    for (const [x, y] of [[0, 0], [1, 0], [0, 1], [1, 1]]) assert.notEqual(around(m, x, y), INDIGO, `${name} corner ${x},${y} is not a dark block`);
    assert.equal(share(m, INDIGO), 0, `${name} has no deep indigo at all`);
    assert.ok(share(m, SEA) + share(m, PERI) >= 0.4, `${name} is mostly the bright colours`);
  }
});

test('the dither is a soft mix, never one checkerboard, with no lonely dot and no star: the sparkles are placed in the page on purpose, in mirrored pairs', () => {
  for (const [name, m] of Object.entries(maps)) {
    const g = grid(m);
    let two = 0;
    let checker = 0;
    let dots = 0;
    let stars = 0;
    for (let y = 1; y < m.h - 2; y++) for (let x = 1; x < m.w - 2; x++) {
      const [a, b, c, d] = [g[y][x], g[y][x + 1], g[y + 1][x], g[y + 1][x + 1]];
      if (new Set([a, b, c, d]).size === 2) two++;
      if (a === d && b === c && a !== b) checker++;
      const near = [g[y - 1][x], g[y + 1][x], g[y][x - 1], g[y][x + 1]];
      if (a !== '6086f2' && near.every((n) => n === '6086f2')) dots++;
      if (a === 'ffffff' && near.every((n) => n === 'ffffff')) stars++;
    }
    assert.ok(two >= 400, `${name} has ${two} dithered cells`);
    assert.ok(checker / two <= 0.4, `${name}: ${(100 * checker / two).toFixed(0)}% of the dither is the plain checkerboard`);
    assert.equal(dots, 0, `${name} has ${dots} lonely dots floating in the sea`);
    assert.equal(stars, 0, `${name} has ${stars} loose stars baked in`);
  }
});

test('the page light has no deep indigo and no edge blue strip along the sides or corners', async () => {
  const { readPng } = await import('./png.mjs');
  const INDIGO = '120c9e', EDGE = '4956d7', SEA = '6086f2';
  for (const name of ['wide', 'tall']) {
    const m = readPng(`img/light-${name}.png`);
    let indigo = 0;
    const perColumn = new Array(m.w).fill(0);
    for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) {
      if (m.at(x, y) !== INDIGO) continue;
      indigo++;
      perColumn[x]++;
      const [u, v] = [x / (m.w - 1), y / (m.h - 1)];
      assert.ok((u <= 0.1 || u >= 0.9) && (v <= 0.12 || v >= 0.88), `${name}: indigo at ${u.toFixed(2)},${v.toFixed(2)} is not in a far corner`);
    }
    assert.ok(indigo / (m.w * m.h) <= 0.03, `${name}: indigo is ${((indigo / (m.w * m.h)) * 100).toFixed(1)}%`);
    assert.ok(Math.max(...perColumn) / m.h <= 0.15, `${name}: no column is more than 15% indigo`);
    let edge = 0;
    for (let y = Math.round(m.h * 0.2); y < Math.round(m.h * 0.8); y++) if (m.at(m.w - 1, y) === EDGE) edge++;
    assert.equal(edge, 0, `${name}: the right edge is light, never a dark strip`);
    assert.equal(m.at(Math.round(m.w / 2), Math.round(m.h / 2)), SEA);
  }
});

test('the periwinkle glow is mirrored: every light square on the left has its twin on the right, so the hero has no one-sided blob', () => {
  for (const [name, m] of Object.entries(maps)) {
    let lonely = 0;
    for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w / 2; x++) if (m.at(x, y) === PERI && m.at(m.w - 1 - x, y) !== PERI) lonely++;
    assert.equal(lonely, 0, `${name}: ${lonely} left glow squares have no twin on the right`);
    assert.equal(around(m, 0.8, 0.22), PERI, `${name} top right glow`);
  }
});
