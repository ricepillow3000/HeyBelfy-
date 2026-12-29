import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared } from './css.mjs';

const button = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];

test('John 2026-12-27: his drawing is the whole of her, so nothing is laid over it: no rim line, no shine, no ceiling light', () => {
  assert.match(button, /^<button class="win-logo" type="button" aria-label="[^"]+">\s*<span class="logo-body">\s*<svg[\s\S]*<\/svg>\s*<\/span>\s*<\/button>$/, 'his picture and nothing else inside her button');
  for (const sel of ['.rim', '.gloss', '.gloss::before', '.gloss::after']) assert.deepEqual(declared(sel), {}, `${sel} is gone`);
  assert.doesNotMatch(css, /\.(rim|gloss)(?![\w-])/, 'no rule is left to paint glass on her');
  assert.doesNotMatch(motion, /\.(rim|gloss)(?![\w-])/);
});

test('John, 2026-12-12: "remove the random shapes on the logo." No bubbles or sparkles float inside Belfy\'s glass', () => {
  assert.doesNotMatch(html, /fizz/);
  assert.doesNotMatch(css, /fizz|@keyframes rise\b/);
});
