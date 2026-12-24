import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared } from './css.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('no italic anywhere in the styles: no italic or oblique style, no italic font face, no synthetic slant', () => {
  assert.doesNotMatch(css, /font-style:\s*(italic|oblique)/i);
  assert.doesNotMatch(css, /\bfont:[^;}]*\b(italic|oblique)\b/i);
  assert.doesNotMatch(css, /@font-face\{[^}]*font-style/i, 'no face is declared with a style at all');
  assert.doesNotMatch(css, /transform:[^;}]*skew|rotate:\s*[^;}]*skew/i, 'no skew standing in for a slant');
  const synthesis = declared('html')['font-synthesis'];
  assert.equal(synthesis, 'weight', 'the browser may fake a bold weight but never a slant');
});

test('the slanted by default tags are reset to upright, and the page does not use them for words', () => {
  assert.equal(declared('i, em, cite'.split(', ')[0])['font-style'], 'normal');
  assert.match(css, /(^|\n)i,em,cite\{font-style:normal\}/);
  assert.doesNotMatch(html, /<(em|cite|dfn|var|address)\b/i, 'no tag that browsers slant');
  for (const m of html.matchAll(/<i\b[^>]*>([\s\S]*?)<\/i>/g)) assert.equal(m[1], '', 'an i tag is only an empty drawing piece, never words');
  assert.doesNotMatch(html, /font-style\s*[=:]/i, 'no inline or svg italic');
});

test('no italic font file or serif face ships: the Instrument Serif files, face, licence and credit are gone, John 2026-12-23 dropped Pixelify Sans too, headlines are upright Figtree', () => {
  assert.deepEqual(readdirSync(at('fonts/')).sort(), ['Figtree.ttf', 'GeistMono.woff2', 'Inter-500.woff2']);
  assert.deepEqual(readdirSync(at('licenses/')).sort(), ['OFL-figtree.txt', 'OFL-geistmono.txt', 'OFL-inter.txt']);
  assert.doesNotMatch(css, /Instrument|--serif|Pixelify/);
  assert.doesNotMatch(html, /Instrument|InstrumentSerif|Pixelify/i);
  for (const sel of ['h1', 'h2', 'h3']) assert.equal(declared(sel)['font-family'], undefined, `${sel} inherits the page sans`);
  assert.equal(declared('h1')['font-weight'], '600');
});
