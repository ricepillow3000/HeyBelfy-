import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, blocks, outsideMedia } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const notesBar = html.match(/<div class="window-bar" id="notes">([\s\S]*?)<\/div>/)?.[1] ?? '';
const stickers = [...html.matchAll(/<button class="gif( drift)?"[^>]*data-file="([^"]+)"/g)].map((m) => ({ drift: !!m[1], file: m[2] }));

test('John 2026-12-23, "bombarded with a lot of words": on a laptop the notes window starts closed and only opens when asked, a phone keeps it in the page', () => {
  assert.equal(declared('.win-founder:not(.open)', desk).display, 'none', 'closed until the notes button, the john\'s note icon or a notes link opens it');
  assert.equal(declared('.win-founder:not(.open)', outsideMedia).display, undefined, 'phones never hide it');
  assert.equal(declared('.win-founder:not(.open)', elsewhere).display, undefined, 'tablets never hide it');
  assert.equal(declared('.note>.win-founder', desk).position, 'absolute', 'an open notes window floats over the right column like a Win98 window, it does not push the rooms down');
  assert.match(js, /classList\.add\('open'\)/, 'app.js opens it');
  assert.match(js, /classList\.remove\('open'\)/, 'and closes it');
});

test('the notes title bar gets real minimize and close buttons on a laptop, and a phone keeps its three plain glyphs', () => {
  const buttons = [...notesBar.matchAll(/<button class="bar-btn" type="button" aria-label="([^"]+)"><i aria-hidden="true"><\/i><\/button>/g)].map((m) => m[1]);
  assert.deepEqual(buttons, ['minimize notes', 'close notes']);
  assert.equal((notesBar.match(/<i aria-hidden="true"><\/i>/g) || []).length, 5, 'the three glyphs stay, plus one inside each button');
  assert.equal(declared('.bar-btn', outsideMedia).display, 'none', 'no button that does nothing on a phone');
  assert.equal(declared('.bar-btn', desk).display, 'grid');
});

test('John 2026-12-23: a laptop shows two GIF stickers up top, the alarm clock and the baby seal, and the rest drift lower down the margins', () => {
  assert.deepEqual(stickers.filter((s) => !s.drift).map((s) => s.file).sort(), ['alarm.gif', 'babyseal.gif']);
});

test('John 2026-12-23: the legal line under the email keeps every word, stays 14px, and turns a softer colour that still reads 4.5 to 1', () => {
  const ink = resolve('var(--ink)');
  for (const [where, colour, face] of [['phone', declared('.privacy').color, 'var(--desk)'], ['laptop', declared('.hero .privacy', desk).color, 'var(--white)']]) {
    assert.ok(colour, `${where}: the legal line has its own colour`);
    const r = ratio(resolve(colour), resolve(face));
    assert.ok(r >= 4.5, `${where}: ${colour} on ${face} is ${r.toFixed(2)}`);
    assert.ok(r < ratio(ink, resolve(face)), `${where}: softer than the ink of the words above it`);
  }
  assert.equal(declared('.privacy')['font-size'], '.875rem');
  assert.doesNotMatch(desk, /\.privacy\{[^}]*(display:none|visibility:hidden)/);
});
