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
  assert.equal(declared('[data-phone] .win-founder:not(.open)', desk).display, 'none', 'closed until the notes button, the john\'s note icon or a notes link opens it. pin.js sets data-phone, so with no JavaScript the notes stay open');
  assert.equal(declared('[data-phone] .win-founder:not(.open)', outsideMedia).display, undefined, 'phones never hide it');
  assert.equal(declared('[data-phone] .win-founder:not(.open)', elsewhere).display, undefined, 'tablets never hide it');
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

test('the white seal and the snow on the mountain wear a thin blue edge in the white laptop window, or only the seal\'s eyes would show', () => {
  assert.match(declared('.hero .px-seal', desk).filter ?? '', /^(drop-shadow\(-?[01](px)? -?[01](px)? var\(--edge\)\) ?){4}$/);
  assert.equal(declared('.hero .peak', desk).filter, declared('.hero .px-seal', desk).filter);
  assert.ok(ratio(resolve('var(--edge)'), resolve('var(--white)')) >= 3);
});

test('John 2026-12-23: the legal line under the email keeps every word, stays 14px, reads 4.5 to 1 everywhere, and is softer than the other words in the white laptop window', () => {
  assert.equal(declared('.privacy').color, undefined, 'on a phone it sits on the blue desk, so it keeps the white of the words around it');
  assert.equal(declared('.privacy a').color, 'inherit', 'and so do its links');
  const soft = declared('.hero .privacy', desk).color;
  for (const [where, colour, face] of [['phone', declared('.hero').color, 'var(--desk)'], ['laptop', soft, 'var(--white)']]) {
    const r = ratio(resolve(colour), resolve(face));
    assert.ok(r >= 4.5, `${where}: ${colour} on ${face} is ${r.toFixed(2)}`);
  }
  assert.ok(ratio(resolve(soft), resolve('var(--white)')) < ratio(resolve('var(--ink)'), resolve('var(--white)')), 'laptop: softer than the ink above it');
  assert.equal(declared('.privacy')['font-size'], '.875rem');
  assert.doesNotMatch(desk, /\.privacy\{[^}]*(display:none|visibility:hidden)/);
});
