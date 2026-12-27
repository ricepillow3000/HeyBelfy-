import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const FACES = { sea: '#7F8FE0', peri: '#A9B4EE', edge: '#5661B6', pale: 'var(--pale)', icy: '#F3E9F1', white: '#FFFBF5', desk: '#B4BFF5' };

test('Belfy\'s focus ring alternates white, ink, white: an ink line between two white lines, so some part of it holds 3 to 1 on every face it crosses', () => {
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)');
  assert.match(ring['box-shadow'], /0 0 0 \.75rem var\(--white\),0 0 0 calc\(\.75rem \+ 6px\) var\(--white\)$/, 'a white band inside the ink line and a white line outside it');
  assert.equal(ring['outline-offset'], '.75rem', 'the ink line starts where the inner white band ends, in the same unit as the band');
  for (const [name, face] of Object.entries({ ...FACES, deep: '#34387F', indigo: '#120C9E' })) {
    const best = Math.max(ratio(resolve('var(--ink)'), resolve(face)), ratio(resolve('var(--white)'), resolve(face)));
    assert.ok(best >= 3, `a part of the ring holds 3 to 1 on the ${name} face (${best.toFixed(2)})`);
  }
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--white)')) >= 3, 'ink against its white neighbours');
});

test('the old white only ring would have failed on the pale caption window, which is why the ring has an ink line', () => {
  assert.ok(ratio(resolve('var(--white)'), resolve('var(--pale)')) < 3);
  assert.ok(ratio(resolve('var(--white)'), resolve('#A9B4EE')) < 3);
});

test('John 2026-12-27: his drawing stands on its own, with no rim or ring painted around her; the thick indigo ring only shows when a keyboard lands on her', () => {
  const resting = declared('.win-logo');
  assert.equal(resting['box-shadow'], undefined, 'no glass rim, no ring');
  assert.equal(resting.border, undefined, 'no frame either');
  assert.equal(resting.background, 'transparent', 'nothing behind his lines');
  assert.match(declared('.win-logo:focus-visible')['box-shadow'], /^0 0 0 \.5rem var\(--indigo\),/);
});

test('John 2026-12-23: the white is a warm cream, like paper under a lamp, so the page feels cozy and never harsh', () => {
  assert.deepEqual(resolve('var(--white)'), [255, 251, 245]);
});
