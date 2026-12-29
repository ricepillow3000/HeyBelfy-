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

test('a press is 0.97 in .12s, a window stays put under the mouse, and (John 2026-12-27, like his favorite page) the start menu slides for .4s and never fades', () => {
  assert.equal(inMotion('.bevel:active').scale, '.97');
  assert.equal(inMotion('.bevel').transition, 'transform .12s ease,scale .12s ease,background .2s');
  assert.deepEqual(inMotion('.start-menu'), { transition: '.4s cubic-bezier(.37,0,.63,1)', 'transition-property': 'translate,clip-path,visibility' });
  for (const r of rulesIn()) if (r.sels.some((s) => /^\.start-menu(?![\w-])[^ >]*$/.test(s))) assert.deepEqual([r.decls.animation, r.decls.opacity], [undefined, undefined], r.sels.join());
  assert.equal(inMotion('.foot a').transition, 'color .15s ease');
});

test('nothing here moves for a visitor who asked for less motion', () => {
  for (const sel of ['.bevel', '.start-menu', '.start-menu[hidden]', '.start-menu a', '.foot a']) {
    assert.equal(rule(sel, outsideMedia).match(/transition|animation/), null, `${sel} has no transition outside the motion block`);
  }
});
