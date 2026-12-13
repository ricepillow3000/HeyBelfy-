import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared, rulesIn, keyframes, anim } from './css.mjs';
import { logo } from './colour.mjs';

const button = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];

test('the bubble has a glossy rim highlight and a soft inner light, both made of layered solid rings and see through spans, never a gradient', () => {
  assert.match(button, /<span class="rim" aria-hidden="true"><\/span><span class="gloss" aria-hidden="true"><\/span>\s*<\/button>/, 'two decoration spans after the picture, nothing else');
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

test('John, 2026-12-12: "remove the random shapes on the logo." No bubbles or sparkles float inside Belfy\'s glass', () => {
  assert.doesNotMatch(html, /fizz/);
  assert.doesNotMatch(css, /fizz|@keyframes rise\b/);
});
