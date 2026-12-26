import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

const PERI = '87a0ff';

test('John 2026-12-22, teal like nostalgiasoup: the middle sections are a flat faded teal desk, with no picture on them', () => {
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel).background, 'var(--desk)', `${sel} is the desk`);
    assert.equal(declared(sel)['background-image'], undefined, `${sel} has no dot grid`);
  }
});

test('John 2026-12-23: (2026-12-26: ink on the light desk, cream on the dark one) words on the desk stand out, so they pass 4.5 to 1 on it', async () => {
  const { palette, resolve, ratio } = await import('./colour.mjs');
  assert.equal(declared('.hero').color, 'var(--lit)', 'the hero words follow the mode');
  for (const mode of ['light', 'dark']) assert.ok(ratio(resolve('var(--lit)', palette(mode)), resolve('var(--desk)', palette(mode))) >= 4.5, `${mode}: words on the desk`);
  assert.equal(declaredAt('.hero', 90)['min-height'], '0', 'from a tablet up the hero is exactly as tall as its content, so there is no empty teal under the pills');
  assert.equal(PERI.length, 6);
});
