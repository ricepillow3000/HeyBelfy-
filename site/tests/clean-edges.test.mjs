import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readPng } from './png.mjs';
import { css } from './source.mjs';
import { declared } from './css.mjs';

const dark = '4956d7';
const rim = (file, from, to) => {
  const png = readPng(file);
  const found = [];
  for (let y = 0; y < png.h * 0.8; y++) for (let x = 0; x < png.w; x++) if (x >= from && x < to && png.at(x, y) === dark) found.push([x, y]);
  return found.length;
};

test('the sky pictures show no dark dither wall or rail of squares down either edge of the screen: the sides are plain sea', () => {
  assert.equal(rim('img/light-wide.png', 44, 50) + rim('img/light-wide.png', 190, 199), 0, 'the wide sky is drawn 150 percent wide: the screen starts at column 40, so only a thin clean edge of 4 columns may be dark');
  assert.equal(rim('img/light-tall.png', 38, 44) + rim('img/light-tall.png', 90, 99), 0, 'the tall sky is drawn 210 percent wide, so only its middle shows, and the same thin edge');
});

test('the sound bubbles leave room below them, so the ring button never touches them', () => {
  assert.equal(declared('.noise').margin, 'var(--s2) var(--s3) var(--s4)', 'a 16px margin under each bubble, 12px or more of clear space to the button');
});
