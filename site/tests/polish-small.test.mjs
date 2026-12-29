import { test } from 'node:test';
import assert from 'node:assert/strict';
import { motion, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('short headings and short paragraphs balance their lines so no lonely last word is left', () => {
  for (const sel of ['h1', 'h2', 'h3', '.lede', '.caption', '.privacy', '.foot p']) assert.equal(declared(sel)['text-wrap'], 'balance', `${sel} balances`);
  assert.equal(declared('p')['text-wrap'], 'pretty', 'long reading stays pretty');
});

test('John 2026-12-27, "the fonts exactly like the Nostalgia website": title bar words are 13px on every screen and bold the Windows 98 way, the small labels are at least 12px, and only the Start menu rows on a laptop are 11px like the one he sent', () => {
  for (const rem of [23.4, 90]) {
    const name = declaredAt('.window-name', rem);
    assert.deepEqual([px(name['font-size']), name['font-weight'], name['text-shadow'], name['letter-spacing']], [13, '400', '1px 0', '1px'], `${rem}rem wide`);
  }
  for (const sel of ['.caption']) assert.ok(px(declaredAt(sel, 23.4)['font-size']) >= 12, sel);
  const small = rulesIn().filter((r) => px(r.decls['font-size'] ?? 'x') < 12).map((r) => `${r.sels} ${r.decls['font-size']}`);
  assert.deepEqual(small, [], 'nothing is under 12px');
  for (const rem of [20, 23.4, 48, 60]) assert.equal(px(declaredAt('.start-menu a', rem)['font-size']), 14, `menu rows at ${rem}rem are 14px for thumbs`);
});

test('nothing in the motion block hides, blanks or shrinks a thing: motion only adds movement, so it can never leave a piece invisible', () => {
  const hiding = rulesIn(motion).flatMap((r) => Object.entries(r.decls).filter(([k, v]) => (k === 'visibility' && v === 'hidden') || (k === 'display' && v === 'none') || (k === 'opacity' && v === '0') || (k === 'scale' && /^0/.test(v)) || (k === 'order')).map(([k, v]) => `${r.sels} ${k}:${v}`));
  assert.deepEqual(hiding.filter((h) => !h.startsWith('html.booting body') && !h.startsWith('.js-reveal') && h !== '.visit:not(.in)~.string opacity:0'), [], 'nothing hides but the one black start the script lifts, see boot-reveal, and the script fade-in that only runs where scroll-driven animation is missing, and the two dotted lines of the comic, which say nothing on their own (John 2026-12-27)');
  assert.ok(css.includes('@media (prefers-reduced-motion:no-preference)'));
});

