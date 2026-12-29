import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { palette, resolve, ratio } from './colour.mjs';

const FACES = { sea: 'var(--sea)', peri: 'var(--peri)', edge: 'var(--edge)', gray: 'var(--icy)', white: 'var(--white)', desk: 'var(--desk)', deep: 'var(--deep)', indigo: 'var(--indigo)' };

test('Belfy\'s focus ring alternates white, ink, white: an ink line between two white lines, so some part of it holds 3 to 1 on every face it crosses, in light and dark', () => {
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)');
  assert.match(ring['box-shadow'], /0 0 0 \.75rem var\(--white\),0 0 0 calc\(\.75rem \+ 6px\) var\(--white\)$/, 'a white band inside the ink line and a white line outside it');
  assert.equal(ring['outline-offset'], '.75rem', 'the ink line starts where the inner white band ends, in the same unit as the band');
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    for (const [name, face] of Object.entries(FACES)) {
      const best = Math.max(...['var(--ink)', 'var(--white)'].map((line) => ratio(resolve(line, vars), resolve(face, vars))));
      assert.ok(best >= 3, `${mode}: a part of the ring holds 3 to 1 on the ${name} face (${best.toFixed(2)})`);
    }
    assert.ok(ratio(resolve('var(--ink)', vars), resolve('var(--white)', vars)) >= 3, `${mode}: ink against its white neighbours`);
  }
});

test('the old white only ring would have failed on the gray windows, which is why the ring has an ink line', () => {
  assert.ok(ratio(resolve('var(--white)'), resolve(FACES.gray)) < 3);
  assert.ok(ratio(resolve('var(--white)'), resolve(FACES.peri)) < 3);
});

test('John 2026-12-27: his drawing stands on its own, with no rim or ring painted around her; the thick indigo ring only shows when a keyboard lands on her', () => {
  const resting = declared('.win-logo');
  assert.equal(resting['box-shadow'], undefined, 'no glass rim, no ring');
  assert.equal(resting.border, '0', 'no frame either, not even the one a browser gives a button');
  assert.equal(resting.background, 'transparent', 'nothing behind his lines');
  assert.match(declared('.win-logo:focus-visible')['box-shadow'], /^0 0 0 \.5rem var\(--indigo\),/);
});

test('John 2026-12-23: the white is a warm cream, like paper under a lamp, so the page feels cozy and never harsh', () => {
  assert.deepEqual(resolve('var(--white)'), [255, 251, 245]);
});
