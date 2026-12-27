import { test } from 'node:test';
import { boot, node } from './boot.mjs';
import assert from 'node:assert/strict';
import { html, css, js, blocks, outsideMedia } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const notesBar = html.match(/<div class="window-bar" id="notes">([\s\S]*?)<\/div>/)?.[1] ?? '';

test('John 2026-12-23, "bombarded with a lot of words": on a laptop the notes window starts closed and only opens when asked, a phone keeps it in the page', () => {
  assert.equal(declared('[data-phone] .win-founder:not(.open)', desk).display, 'none', 'closed until the notes button, the our notes icon or a notes link opens it. pin.js sets data-phone, so with no JavaScript the notes stay open');
  assert.equal(declared('[data-phone] .win-founder:not(.open)', outsideMedia).display, undefined, 'phones never hide it');
  assert.equal(declared('[data-phone] .win-founder:not(.open)', elsewhere).display, undefined, 'tablets never hide it');
  assert.equal(declared('.win-founder.open', desk).position, 'fixed', 'an open notes window pops up over the page, it does not push the rooms down');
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

test('John 2026-12-23: the first screen has no stickers now, all nine wait in their own window further down, so the first thing you see is Belfy', () => {
  const stickers = [...html.matchAll(/<button class="gif"/g)].map((m) => m.index);
  assert.equal(stickers.length, 9);
  assert.ok(stickers.every((at) => at > html.indexOf('<section class="meet"')));
});

test('John 2026-12-23: the white seal moved into the stickers window, where it and the stickers sit on a soft colour and never on white, or only the seal\'s eyes would show', () => {
  const faces = { '.toys': declared('.toys').background, '.sheet': declared('.sheet').background };
  assert.deepEqual(faces, { '.toys': 'var(--peri)', '.sheet': 'var(--sea)' });
  assert.equal(declared('.gif').background, 'none', 'no white card behind a sticker');
  for (const [sel, face] of Object.entries(faces)) assert.ok(ratio(resolve('#FFFFFF'), resolve(face)) >= 1.75, `white art on ${sel}`);
  assert.doesNotMatch(desk, /\.(toys|sheet|gif)\{[^}]*background/, 'a laptop keeps the same colours behind them');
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

test('John 2026-12-26: turning a tablet into a laptop keeps the notes open if they were the last thing you used, even when the browser drops the focus first', () => {
  const turn = (used) => {
    const founder = node({ parentElement: node(), contains: (el) => el === founder, showModal() { this.shown = true; } });
    const page = boot({ pieces: { '.win-founder': founder, '#start-menu': node({ hidden: true }) }, lists: { '.tile, .window:not(.photo)': [founder] } });
    const desk = page.media.filter((m) => m.q.includes('min-width: 80rem'));
    for (const m of desk) m.query.matches = false;
    if (used) for (const fn of page.windowEvents.focusin) fn({ target: { closest: () => founder } });
    for (const m of desk) m.query.matches = true;
    for (const m of desk.filter((d) => d.type === 'change')) m.fn();
    assert.equal(founder.classList.contains('open'), Boolean(founder.shown), 'open means popped up');
    return founder.classList.contains('open');
  };
  assert.equal(turn(true), true, 'the notes were in use');
  assert.equal(turn(false), false, 'the notes were not in use, so they stay tucked away');
});
