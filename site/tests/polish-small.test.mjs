import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, motion, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const len = (v) => (v.startsWith('var(') ? px(declared(':root')[v.match(/var\((--[\w-]+)\)/)[1]]) : px(v));

test('short headings and short paragraphs balance their lines so no lonely last word is left', () => {
  for (const sel of ['h1', 'h2', 'h3', '.lede', '.caption', '.tile-copy p', '.privacy', '.signature', '.foot p']) assert.equal(declared(sel)['text-wrap'], 'balance', `${sel} balances`);
  assert.equal(declared('p')['text-wrap'], 'pretty', 'long reading stays pretty');
});

test('title bar words are 13px, and the other pixel and mono micro labels are at least 12px', () => {
  assert.equal(px(declaredAt('.window-name', 23.4)['font-size']), 16);
  assert.ok(px(declaredAt('.window-name', 90)['font-size']) >= 13);
  for (const sel of ['.eyebrow', '.pixel-note', '.caption']) assert.ok(px(declaredAt(sel, 23.4)['font-size']) >= 12, sel);
  const small = rulesIn().filter((r) => px(r.decls['font-size'] ?? 'x') < 12).map((r) => `${r.sels} ${r.decls['font-size']}`);
  assert.deepEqual(small.filter((s) => !/window-bar i/.test(s)), [], 'nothing is under 12px but the tiny window glyphs');
});

test('nothing in the motion block hides, blanks or shrinks a thing: motion only adds movement, so it can never leave a piece invisible', () => {
  const hiding = rulesIn(motion).flatMap((r) => Object.entries(r.decls).filter(([k, v]) => (k === 'visibility' && v === 'hidden') || (k === 'display' && v === 'none') || (k === 'opacity' && v === '0') || (k === 'scale' && /^0/.test(v)) || (k === 'order')).map(([k, v]) => `${r.sels} ${k}:${v}`));
  assert.deepEqual(hiding.filter((h) => !h.startsWith('html.booting body') && !h.startsWith('.js-reveal')), [], 'nothing hides but the one black start the script lifts, see boot-reveal, and the script fade-in that only runs where scroll-driven animation is missing');
  assert.ok(css.includes('@media (prefers-reduced-motion:no-preference)'));
});

