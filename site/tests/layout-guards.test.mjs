import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, outsideMedia } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio, palette } from './colour.mjs';

const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);

test('the page never scrolls sideways: the main column clips what pokes out', () => {
  assert.equal(declared('main')['overflow-x'], 'clip', 'a scrollbar makes 100vw wider than the page, clip the overflow');
});

test('John 2026-12-27: his colours keep words at 4.5 to 1 on every face that holds words, the gray window frame too, and the two mid blues that cannot do that hold only pictures', () => {
  for (const [zone, ink] of [['--icy', '--ink'], ['--icy', '--deep'], ['--white', '--ink'], ['--white', '--edge'], ['--white', '--link'], ['--pink', '--ink'], ['--desk', '--ink'], ['--edge', '--white'], ['--deep', '--white'], ['--indigo', '--white'], ['--glow', '--white']]) {
    assert.ok(ratio(resolve(`var(${ink})`), resolve(`var(${zone})`)) >= 4.5, `${ink} on ${zone}`);
  }
  const gray = [['.tile>h3', '.tile'], ['.note-tab', '.note-tab'], ['.founder', '[role="tabpanel"]'], ['.founder span', '[role="tabpanel"]'], ['.founder strong', '[role="tabpanel"]'], ['.caption', '[role="tabpanel"]'], ['.song-note', '[role="tabpanel"]'], ['.gallery-foot', '.gallery-foot'], ['.bevel', '.bevel'], ['.start-menu a', '.start-menu'], ['.window-bar i', '.window-bar i']];
  for (const mode of ['light', 'dark']) for (const [sel, face] of gray) {
    const vars = palette(mode);
    assert.equal(declared(face).background, 'var(--icy)', `${face} is the gray`);
    const got = ratio(resolve(declared(sel).color ?? 'var(--words)', vars), resolve('var(--icy)', vars));
    assert.ok(got >= 4.5, `${mode}: ${sel} on the gray is ${got.toFixed(2)}`);
  }
  for (const pictures of ['.sheet', '.toys']) assert.match(declared(pictures).background, /^var\(--(sea|peri)\)$/);
  const stickers = html.match(/<div class="tile-body">\s*<div class="sheet">[\s\S]*?<\/article>/)[0];
  assert.equal(stickers.replace(/<[^>]+>/g, '').trim(), '', 'no loose words on the blue sticker sheet');
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--icy)')) >= 4.5, 'captions read on the ice');
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--white)')) >= 4.5, 'and on white');
});

test('John 2026-12-27: start is a flat button big enough for a thumb on a phone and never under 24px for a mouse, the menu opens from start, and every line in the menu is a 44px Win98 bevel', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  assert.match(bar, /<button class="start" type="button" aria-expanded="false" aria-controls="start-menu">/);
  assert.match(bar, /<div class="start-menu" id="start-menu"[^>]* hidden>/);
  for (const sel of ['.start', '.quick']) {
    const [phone, laptop] = [declared(sel, outsideMedia), declared(sel)];
    for (const side of ['min-width', 'min-height']) {
      assert.ok(px(phone[side]) >= 44, `${sel} ${side} on a phone`);
      assert.ok(px(laptop[side]) >= 24, `${sel} ${side} on a laptop`);
    }
  }
  const lines = [...bar.matchAll(/<li><a class="([^"]*)"/g)].map((m) => m[1].split(' ')[0]);
  assert.ok(lines.length >= 8);
  assert.deepEqual([...new Set(lines)], ['bevel']);
  assert.ok(px(declared('.bevel')['min-height']) >= 44);
});

test('no lonely last words: the headline and lede balance, the letter lines pretty-wrap', () => {
  assert.equal(declared('h1')['text-wrap'], 'balance');
  assert.equal(declared('h2')['text-wrap'], 'balance');
  assert.equal(declared('p')['text-wrap'], 'pretty');
});

test('an empty status line under a form takes no room', () => {
  const note = declared('.form-note:empty');
  assert.equal(note['min-height'], '0');
  assert.equal(note.margin, '0');
});

test('no word on the page is smaller than 14px, except the 13px names on the title bars, the tiny glyphs inside the window buttons, and the 12px clock John drew small in the corner', () => {
  const allowed = { '.window-name': 13, '.window-bar i': 12, '.photo .window-bar .bevel': 12, '.tray-clock': 12 };
  const small = [];
  let looked = 0;
  for (const r of rulesIn()) {
    const size = px(r.decls['font-size'] ?? r.decls.font?.match(/[\d.]+(?:rem|px)/)?.[0] ?? '');
    if (Number.isNaN(size)) continue;
    looked++;
    for (const sel of r.sels) if (size < (allowed[sel] ?? 14)) small.push(`${sel} is ${size}px`);
  }
  assert.deepEqual(small, []);
  assert.ok(looked >= 15, `${looked} sizes looked at`);
  for (const sel of ['.window-name', '.caption', '.capsule-line']) {
    for (const rem of [23.4, 48, 90]) assert.ok(px(declaredAt(sel, rem)['font-size']) >= 13, `${sel} is 13px at the least at ${rem}rem`);
  }
  assert.match(css, /\.window-bar i\{[^}]*font-size:\.75rem/);
});
