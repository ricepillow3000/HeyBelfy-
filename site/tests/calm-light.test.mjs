import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

const PERI = '87a0ff';

test('John 2026-12-22: the middle sections are the calm liminal wall yellow, flat and plain', () => {
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel).background, 'var(--wall)', `${sel} is the wall`);
    assert.equal(declared(sel)['background-image'], undefined);
  }
});

test('words on the light map are ink, so they pass 4.5 to 1 on the blue', async () => {
  const { resolve, ratio } = await import('./colour.mjs');
  for (const sel of ['.hero-copy']) {
    assert.equal(declared(sel).color, 'var(--ink)', `${sel} words are ink`);
  }
  for (const bg of ['sea', 'peri']) assert.ok(ratio(resolve('var(--ink)'), resolve(`var(--${bg})`)) >= 4.5, `ink on ${bg}`);
  assert.equal(declaredAt('.hero', 90)['min-height'], '0', 'from a tablet up the hero is exactly as tall as its content, so there is no empty blue under the pills');
  assert.equal(PERI.length, 6);
});
