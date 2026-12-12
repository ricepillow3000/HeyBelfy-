import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readPng } from './png.mjs';

const edge = readPng('img/edge.png');
const row = (y) => Array.from({ length: edge.w }, (_, x) => edge.at(x, y));

test('the pixel step between the blue and the ice is regular, never random noise: every row repeats every 2 pixels and the whole width is the same pattern', () => {
  for (let y = 0; y < edge.h; y++) {
    const r = row(y);
    for (let x = 2; x < edge.w; x++) assert.equal(r[x], r[x - 2], `row ${y} breaks its pattern at column ${x}`);
  }
});

test('each dither row mixes at most two neighbouring tones, so the step reads as a clean ramp', () => {
  for (let y = 0; y < edge.h; y++) assert.ok(new Set(row(y)).size <= 2, `row ${y} has ${new Set(row(y)).size} tones`);
});
