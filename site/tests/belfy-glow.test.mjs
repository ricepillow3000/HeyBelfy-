import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared, rulesIn, keyframes, anim } from './css.mjs';
import { logo } from './colour.mjs';

const button = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];

test('the bubble has a glossy rim highlight and a soft inner light, both made of layered solid rings and see through spans, never a gradient', () => {
  assert.match(button, /<span class="rim" aria-hidden="true"><\/span><span class="gloss" aria-hidden="true"><\/span><svg class="fizz"[\s\S]*?<\/svg>\s*<\/button>/, 'two decoration spans and the fizz after the picture');
  const rim = declared('.rim');
  assert.match(rim['box-shadow'], /^inset 0 0 0 \.25rem var\(--white\),inset 0 0 0 \.9rem var\(--peri\)$/, 'a bright edge over a wider soft ring, solid logo colours');
  assert.ok(parseFloat(rim.opacity) > 0 && parseFloat(rim.opacity) <= 0.35, 'the inner light is soft');
  const gloss = declared('.gloss');
  assert.match(gloss['box-shadow'], /^inset \.9rem \.9rem 0 -\.55rem var\(--white\)$/, 'a crescent at the top left rim, like the logo');
  assert.ok(parseFloat(gloss.opacity) >= 0.6, 'and it shines');
  for (const sel of ['.rim,.gloss'.split(',')[0], '.gloss']) assert.equal(declared(sel)['pointer-events'], 'none', `${sel} never blocks a press`);
  assert.equal(declared('.rim').position ?? declared('.gloss').position, 'absolute');
  assert.equal(/gradient/.test(JSON.stringify([declared('.rim'), declared('.gloss')])), false, 'the rim shine is layered solid rings');
  assert.doesNotMatch(motion, /\.(rim|gloss)(?![\w-])/, 'the shine is still, so it is safe for everyone');
});

test('the rim spans sit above the picture but below nothing that matters, and are hidden from screen readers', () => {
  assert.equal(declared('.rim').inset, '0');
  assert.equal(declared('.gloss').inset, '0');
  assert.equal(declared('.rim')['z-index'], '3');
  assert.equal(declared('.rim')['border-radius'], '50%', 'round like the bubble');
});

test('the glass has a little life in it: sparkles and bubbles in logo colours in the empty top right, and she is still the only seal, and they bob up once when she is poked', () => {
  const fizz = button.match(/<svg class="fizz"[\s\S]*?<\/svg>/)[0];
  assert.match(fizz, /aria-hidden="true"/);
  assert.doesNotMatch(fizz, /viewBox="0 0 200 200"|<image|<use|Gradient/, 'not a second seal, no gradient');
  const hexes = [...fizz.matchAll(/(?:fill|stroke)="#([0-9A-Fa-f]{6})"/g)].map((m) => m[1].toLowerCase());
  assert.ok(hexes.length >= 4, `${hexes.length} coloured marks`);
  for (const hex of hexes) assert.ok(hex in logo, `${hex} is a logo colour`);
  assert.ok((fizz.match(/<circle/g) ?? []).length >= 4 && (fizz.match(/<path/g) ?? []).length >= 2, 'bubbles and sparkles');
  assert.equal(declared('.fizz')['pointer-events'], 'none', 'never blocks a press');
  const rise = rulesIn(motion).find((r) => r.sels.includes('.win-logo.poked .fizz'));
  assert.match(rise.decls.animation, /^rise \.6s var\(--spring\)$/, 'one bob, only after a poke, only with motion on');
  assert.deepEqual(keyframes('rise').map((f) => Object.keys(f.decls)), [['translate']], 'it moves, it never flashes');
  assert.equal(anim('.win-logo.poked .fizz').infinite, false);
});
