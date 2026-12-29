import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared } from './css.mjs';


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

test('no italic or serif face ships, and headlines are upright, in the page font, and bold (John 2026-12-27: only normal and bold)', () => {
  assert.doesNotMatch(css, /Instrument|--serif|Pixelify/);
  for (const sel of ['h1', 'h2', 'h3']) {
    assert.equal(declared(sel)['font-family'], undefined, `${sel} inherits the page font`);
    assert.equal(declared(sel)['font-weight'], '700', sel);
  }
});
