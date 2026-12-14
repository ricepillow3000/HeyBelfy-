import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, rule, motion, outsideMedia } from './source.mjs';
import { rulesIn } from './css.mjs';

const inMotion = (sel) => rulesIn(motion).filter((r) => r.sels.includes(sel)).reduce((all, r) => ({ ...all, ...r.decls }), {});

test('the hero words are not animated, the stage rises 8px and fades in 0.45s ease-out', () => {
  assert.equal(inMotion('.hero-copy>*').animation, undefined);
  assert.equal(inMotion('.stage').animation, 'enter .45s ease-out .25s backwards');
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
});

test('a press is 0.97 in .12s, a card lifts in .12s with no spring, and the start menu opens in .18s', () => {
  assert.equal(inMotion('.bevel:active').scale, '.97');
  assert.equal(inMotion('.bevel').transition, 'transform .12s ease,scale .12s ease,background .2s');
  assert.equal(inMotion('.tile').transition, 'transform .12s ease');
  assert.equal(inMotion('.start-menu:not([hidden])').animation, 'enter .18s ease');
  assert.equal(inMotion('.foot a').transition, 'color .15s ease');
});

test('nothing here moves for a visitor who asked for less motion', () => {
  for (const sel of ['.bevel', '.tile', '.start-menu:not([hidden])', '.foot a']) {
    assert.equal(rule(sel, outsideMedia).match(/transition|animation/), null, `${sel} has no transition outside the motion block`);
  }
});
