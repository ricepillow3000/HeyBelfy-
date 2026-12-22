import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

const PERI = '87a0ff';

test('the middle sections are calm ice, with nothing on them but the faint dot grid John asked for on 2026-12-22', () => {
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel).background, 'var(--icy)', `${sel} is ice`);
    assert.ok([undefined, 'url(img/dots.svg)'].includes(declared(sel)['background-image']));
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
