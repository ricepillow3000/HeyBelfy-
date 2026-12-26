import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared } from './css.mjs';

const button = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];

test('John 2026-12-25: her bubble looks like clean glass on the light desk: a hair of light on the rim, a soft glow at the top and the bottom with no dark shade, and two blurry ceiling lights on it', () => {
  assert.match(button, /<span class="rim" aria-hidden="true"><\/span><span class="gloss" aria-hidden="true"><\/span>\s*<\/button>/, 'two decoration spans after the picture, nothing else');
  const [line, light, under] = declared('.rim')['box-shadow'].split(/,(?=inset)/).map((layer) => layer.match(/^inset 0 (\S+) (\S+) ?(\S*) rgb\((\d+) (\d+) (\d+)\/(\.\d+)\)$/));
  assert.deepEqual([line[1], line[2], line[3]], ['0', '0', '1px'], 'the rim is one thin line');
  assert.ok(parseFloat(light[1]) > 0 && +light[4] > 200 && +light[7] <= 0.35, 'the light comes from above and is soft');
  assert.ok(parseFloat(under[1]) < 0 && +under[4] > 200 && +under[7] <= 0.5, 'the light under her is soft too, nothing dark');
  const lights = declared('.gloss::before');
  assert.match(lights.background, /^linear-gradient\(rgb\(255 251 245\/\.85\),rgb\(255 251 245\/\.35\)\)$/, 'a warm ceiling light');
  assert.match(lights.filter, /^blur\(/, 'blurry, like a reflection');
  for (const sel of ['.gloss::before', '.gloss::after']) assert.ok(parseFloat(declared(sel).top) < 12, `${sel} sits at the top, under the ceiling`);
  for (const sel of ['.rim', '.gloss']) assert.equal(declared(sel)['pointer-events'], 'none', `${sel} never blocks a press`);
  assert.equal(declared('.rim').position, 'absolute');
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
