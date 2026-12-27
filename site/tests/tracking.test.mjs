import { test } from 'node:test';
import assert from 'node:assert/strict';
import { rulesIn, declared, declaredAt, noPills } from './css.mjs';

const HEADINGS = ['h1', 'h2', '.hero-copy h1', '.say h2', '.tile-ask h2', '.legal h1', '.legal h2'];

test('John 2026-12-27, "the fonts exactly like the Nostalgia website": no words are squeezed, not even the big headings, and only the pills keep their -.54px (John 2026-12-12: an exact heyclicky copy)', () => {
  const tight = rulesIn().flatMap((r) => (parseFloat(r.decls['letter-spacing'] ?? '0') < 0 ? r.sels.map((s) => [s, r.decls['letter-spacing']]) : []));
  assert.deepEqual(tight, [['.glossy', '-.54px']]);
  for (const rem of [23.4, 48, 90]) for (const sel of HEADINGS) assert.equal(declaredAt(sel, rem)['letter-spacing'], undefined, `${sel} at ${rem}rem`);
});

test('small words are never tight', () => {
  for (const sel of ['.window-name', '.clock', '.status', '.capsule-line', '.tile-note']) assert.ok(parseFloat(declared(sel)['letter-spacing'] ?? '0') >= 0, `${sel} is never tight`);
});

test('tracking is written in em or 0, never in px (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt), and h3 and the lede read at normal spacing on every screen', () => {
  for (const r of rulesIn(noPills())) {
    const track = r.decls['letter-spacing'];
    if (track) assert.match(track, /^(-?[\d.]+em|0)$/, `${r.sels.join()} tracks in em`);
  }
  for (const rem of [23.4, 48, 90]) for (const sel of ['h3', '.lede', 'body']) assert.equal(declaredAt(sel, rem)['letter-spacing'], undefined, `${sel} at ${rem}rem`);
});
