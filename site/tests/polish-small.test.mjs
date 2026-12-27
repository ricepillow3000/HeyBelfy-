import { test } from 'node:test';
import assert from 'node:assert/strict';
import { motion, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('short headings and short paragraphs balance their lines so no lonely last word is left', () => {
  for (const sel of ['h1', 'h2', 'h3', '.lede', '.caption', '.privacy', '.foot p']) assert.equal(declared(sel)['text-wrap'], 'balance', `${sel} balances`);
  assert.equal(declared('p')['text-wrap'], 'pretty', 'long reading stays pretty');
});

test('John 2026-12-27, "the fonts exactly like the Nostalgia website": title bar words are bold and 13px on a phone and never under that on a laptop, and the small labels are at least 12px', () => {
  assert.equal(px(declaredAt('.window-name', 23.4)['font-size']), 13);
  assert.ok(px(declaredAt('.window-name', 90)['font-size']) >= 13);
  for (const rem of [23.4, 90]) assert.equal(declaredAt('.window-name', rem)['font-weight'], '700');
  for (const sel of ['.caption']) assert.ok(px(declaredAt(sel, 23.4)['font-size']) >= 12, sel);
  const small = rulesIn().filter((r) => px(r.decls['font-size'] ?? 'x') < 12).map((r) => `${r.sels} ${r.decls['font-size']}`);
  assert.deepEqual(small.filter((s) => !/window-bar i/.test(s)), [], 'nothing is under 12px but the tiny window glyphs');
});

test('nothing in the motion block hides, blanks or shrinks a thing: motion only adds movement, so it can never leave a piece invisible', () => {
  const hiding = rulesIn(motion).flatMap((r) => Object.entries(r.decls).filter(([k, v]) => (k === 'visibility' && v === 'hidden') || (k === 'display' && v === 'none') || (k === 'opacity' && v === '0') || (k === 'scale' && /^0/.test(v)) || (k === 'order')).map(([k, v]) => `${r.sels} ${k}:${v}`));
  assert.deepEqual(hiding.filter((h) => !h.startsWith('html.booting body') && !h.startsWith('.js-reveal')), [], 'nothing hides but the one black start the script lifts, see boot-reveal, and the script fade-in that only runs where scroll-driven animation is missing');
  assert.ok(css.includes('@media (prefers-reduced-motion:no-preference)'));
});

