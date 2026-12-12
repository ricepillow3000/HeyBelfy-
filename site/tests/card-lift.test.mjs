import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, motion, blocks } from './source.mjs';
import { rulesIn, declared } from './css.mjs';

test('a card lifts on hover with transform, so the reveal rule (which owns translate and opacity) can never cancel it', () => {
  const lift = rulesIn(motion).find((r) => r.sels.includes('.tile:hover'));
  assert.ok(lift, 'the lift rule exists inside the motion block');
  assert.deepEqual(Object.keys(lift.decls), ['transform']);
  assert.equal(lift.decls.transform, 'translateY(-3px)');
  for (const r of rulesIn().filter((x) => x.sels.some((s) => /\.reveal/.test(s)))) {
    assert.equal(r.decls.transform, undefined, `${r.sels.join()} must not set transform, or it would beat the hover lift`);
  }
  assert.ok(blocks(css, '@media (hover:hover)').some((b) => b.includes('.tile:hover{transform:translateY(-3px)}')), 'only where a real hover exists');
});

test('the lift is quick: the card transitions transform in .12s on its own and as a reveal, and nothing else owns the property', () => {
  assert.match(declared('.tile').transition ?? css.match(/\.tile\{transition:([^}]*)\}/)?.[1] ?? '', /transform \.12s ease/);
  assert.match(declared('.js-reveal .reveal').transition, /transform \.12s ease/);
  assert.doesNotMatch(css, /\.tile[^{}]*\{[^}]*translate:0 -3px/, 'the old dead translate lift is gone');
});
