import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, rule, motion, outsideMedia } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const inMotion = (sel) => rulesIn(motion).filter((r) => r.sels.includes(sel)).reduce((all, r) => ({ ...all, ...r.decls }), {});

test('the hero words are not animated, the stage rises 8px and fades in 0.45s ease-out', () => {
  assert.equal(inMotion('.hero-copy>*').animation, undefined);
  assert.equal(inMotion('.stage').animation, 'enter .45s ease-out .25s backwards');
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
});

test('feature cards scroll in from 32 percent and 0.836 size, opacity .35s, size .4s on the heyclicky curve, the second of a pair 60ms later', () => {
  const hidden = declared('.js-reveal .tile.reveal');
  assert.equal(hidden.opacity, '.32');
  assert.equal(hidden.scale, '.836');
  assert.equal(hidden.translate, 'none');
  assert.equal(hidden.transition, 'opacity .35s,scale .4s cubic-bezier(.22,1,.36,1),transform .12s ease');
  const shown = declared('.js-reveal .tile.reveal.in');
  assert.deepEqual([shown.opacity, shown.scale], ['1', '1']);
  assert.equal(declared('.js-reveal .tile.rv-late')['transition-delay'], '.06s,.06s,0s');
});

test('windows and other cards keep the slower rise, and the footer reveals on its own curve, its small print 80ms later', () => {
  assert.equal(declared('.js-reveal .reveal').transition, 'opacity .55s,translate .7s cubic-bezier(.2,.7,.25,1),transform .12s ease');
  assert.equal(declared('.js-reveal .foot .reveal').transition, 'opacity .5s,translate .62s cubic-bezier(.2,.9,.25,1)');
  assert.equal(declared('.js-reveal .foot .rv-late')['transition-delay'], '.08s');
  const foot = html.match(/<footer[\s\S]*?<\/footer>/)[0];
  assert.equal((foot.match(/class="[^"]*\breveal\b/g) || []).length, 3, 'the line, the meta line and the licences each reveal');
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
