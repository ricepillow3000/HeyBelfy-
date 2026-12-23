import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const FACES = { sea: '#6086F2', peri: '#87A0FF', edge: '#4956D7', pale: 'var(--pale)', icy: '#E9E7F3', white: '#F8F8FF' };

test('Belfy\'s focus ring alternates white, ink, white: an ink line between two white lines, so some part of it holds 3 to 1 on every face it crosses', () => {
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)');
  assert.match(ring['box-shadow'], /0 0 0 \.75rem var\(--white\),0 0 0 calc\(\.75rem \+ 6px\) var\(--white\)$/, 'a white band inside the ink line and a white line outside it');
  assert.equal(ring['outline-offset'], '.75rem', 'the ink line starts where the inner white band ends, in the same unit as the band');
  for (const [name, face] of Object.entries({ ...FACES, deep: '#23207A', indigo: '#120C9E' })) {
    const best = Math.max(ratio(resolve('var(--ink)'), resolve(face)), ratio(resolve('var(--white)'), resolve(face)));
    assert.ok(best >= 3, `a part of the ring holds 3 to 1 on the ${name} face (${best.toFixed(2)})`);
  }
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--white)')) >= 3, 'ink against its white neighbours');
});

test('the old white only ring would have failed on the pale caption window, which is why the ring has an ink line', () => {
  assert.ok(ratio(resolve('var(--white)'), resolve('var(--pale)')) < 3);
  assert.ok(ratio(resolve('var(--white)'), resolve('#87A0FF')) < 3);
});

test('the base ring stays the thin indigo circle, and the focus ring only adds to it', () => {
  assert.match(declared('.win-logo')['box-shadow'], /^0 0 0 \.5rem var\(--indigo\)$/);
  assert.match(declared('.win-logo:focus-visible')['box-shadow'], /^0 0 0 \.5rem var\(--indigo\),/);
});

test('the white is Ghost White, a soft cool white that matches the blues instead of harsh pure white', () => {
  assert.deepEqual(resolve('var(--white)'), [248, 248, 255]);
});
