import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { table } from '../sound.js';
import { visit } from './alarm-room.mjs';

const meet = sections().find((s) => s.cls === 'meet')?.html ?? '';
const tiles = [...meet.matchAll(/<article class="tile ([^"]*)"([^>]*)>([\s\S]*?)<\/article>/g)].map((m) => ({ cls: m[1].split(/\s+/), attrs: m[2], body: m[3] }));
const tile = (name) => tiles.find((t) => t.cls.includes(`tile-${name}`));
const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');

test('John 2026-12-27: the windows tell the pitch in order: the fix, so far, mornings, desk, hallway, shelf, who it is for, then the stickers for fun', () => {
  assert.deepEqual(tiles.map((t) => t.cls[0]), ['tile-far', 'tile-sofar', 'tile-alarm', 'tile-study', 'tile-checkin', 'tile-cheer', 'tile-who', 'tile-stickers']);
  assert.match(tile('alarm').attrs, /id="alarm"/, 'the what she does links land here');
  assert.doesNotMatch(html, /class="steps"|class="step\b|how-title/, 'the stock three step row is gone');
});

test('John 2026-12-27: on a laptop so far fills the row under the problem and the fix, the alarm fills the next whole row and the three small rooms share the row under it; two windows sit side by side on a tablet, and a phone stacks them all', () => {
  assert.equal(declared('.tile-sofar', desk)['grid-area'], '3/2/4/5', 'what is real comes right under the problem and the fix');
  assert.equal(declared('.tile-alarm', desk)['grid-area'], '5/2/6/5', 'the alarm is the main demo and spans the whole row');
  const day = declared('.day', desk);
  assert.deepEqual([day['grid-area'], day.display, day['grid-template-columns']], ['6/2/7/5', 'grid', 'repeat(3,minmax(0,1fr))'], 'John 2026-12-23: desk, hallway and shelf are one row of three equal windows');
  assert.equal(declared('.tile-problem', desk)['grid-area'], '2/2');
  assert.equal(declared('.tile-far', desk)['grid-area'], '2/4', 'the problem and the fix sit side by side');
  const tablet = declaredAt('.bento', 60);
  assert.deepEqual([tablet.display, tablet['grid-template-columns']], ['grid', 'repeat(2,minmax(0,1fr))']);
  assert.equal(declaredAt('.tile-wide', 60)['grid-column'], 'span 2', 'on a tablet the alarm is wide');
  assert.equal(declaredAt('.tile-checkin', 60)['grid-column'], undefined, 'and the desk and the hallway share a row');
  assert.doesNotMatch(html, /tile-tall/);
  assert.equal(declaredAt('.bento', 23.4)['grid-template-columns'], 'minmax(0,1fr)');
  assert.equal(declaredAt('.tile-wide', 23.4)['grid-column'], undefined);
});

test('each card is a Win98 window: a title bar with a plain name, a flat gray frame, the same raised Win98 edge as the note window, square corners and no soft shadow', () => {
  for (const t of tiles) {
    assert.match(t.body, /^\s*<div class="window-bar"(?: id="[a-z-]+")?><span class="window-name">[^<]+<\/span><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><\/div>/);
    const [, label] = t.attrs.match(/aria-labelledby="([a-z]+-title)"/);
    assert.match(t.body, new RegExp(`<h[23] id="${label}">`), 'a screen reader hears the title that is really there');
  }
  assert.deepEqual(tiles.map((t) => t.body.match(/window-name">([^<]+)/)[1]), ['the fix', 'so far', 'mornings', 'desk', 'front door', 'shelf', 'who it&#39;s for', 'stickers'], 'John 2026-12-23: each name says which part of the pitch it is');
  const card = declared('.tile');
  assert.equal(card.background, 'var(--icy)', 'John 2026-12-27, "I like the gray on that"');
  assert.equal(card.border, undefined, 'no line of its own around the raised edge');
  assert.equal(card['box-shadow'], 'var(--bevel)', 'the raised edge and nothing else');
  assert.equal(declared('.window')['box-shadow'], card['box-shadow'], 'one edge for cards and windows');
  assert.equal(card['border-radius'], '0', 'square like Windows');
});

const parts = (v) => v.split(/,(?![^(]*\))/).map((s) => s.trim());
const blurred = (shadow) => parts(shadow.replace(/var\((--[\w-]+)\)/g, (all, name) => declared(':root')[name] ?? all)).filter((s) => {
  const [, , blur = '0'] = s.replace(/(rgba?|var|calc)\([^)]*\)|#\w+|inset/g, ' ').trim().split(/\s+/);
  return !s.startsWith('inset') && parseFloat(blur) !== 0;
});

test('John 2026-12-27: no window, card, button, toy or sticker has a soft shadow, they are flat like the page he sent, on the small pages too', () => {
  assert.equal(blurred('var(--bevel),0 2px 6px rgba(0,0,0,.2)').length, 1, 'a soft shadow is found');
  assert.equal(blurred('0 0 0 2px var(--ink),var(--btn)').length, 0, 'a hard ring and a bevel are not soft');
  const soft = rulesIn().filter((r) => blurred(r.decls['box-shadow'] ?? '').length).flatMap((r) => r.sels);
  assert.deepEqual(soft, []);
  const tinted = rulesIn().filter((r) => /drop-shadow\(/.test(JSON.stringify(r.decls)));
  assert.deepEqual(tinted.map((r) => [r.sels, r.decls]), [[['.desk-icon:is(:focus,.picked) img', '.desk-icons .toy:is(:focus,.picked) img'], { filter: 'opacity(.5) drop-shadow(0 0 0 #000080) drop-shadow(0 0 0 #000080)' }]], 'the one tint is a picked desktop icon turning navy, with no blur and no offset');
  assert.equal(css.match(/drop-shadow\(/g).length, 2, 'and no other shadow hides outside a plain rule');
});

test('John 2026-12-27: the buttons in the cards are his drawings, each still makes its own sound (John 2026-12-30: the alarm button makes the phone ring instead of a sound of its own), and no sound or style waits for a card button that is gone', () => {
  const cards = meet + html.match(/<div class="tile tile-ask[\s\S]*?<\/section>/)[0];
  const drawn = [...cards.matchAll(/<(a|button) class="(drawn[^"]*)"[^>]*><img[^>]*alt="([^"]+)"/g)].map(([, tag, cls, alt]) => [tag, cls, alt]);
  assert.deepEqual(drawn, [['button', 'drawn ring-btn', 'ring the alarm'], ['a', 'drawn drawn-notes', 'read our notes'], ['a', 'drawn', 'join the waitlist']]);
  const at = (part) => table.findIndex(([ev, sel]) => ev === 'click' && sel.split(', ').includes(part));
  assert.equal(at('.ring-btn'), -1, 'the phone rings, so its button has no sound of its own');
  const v = visit();
  v.press('ring');
  assert.equal(v.rings, 1, 'and pressing it is heard');
  assert.equal(table[at('a[href]')][2], 'tap');
  assert.doesNotMatch(cards, /class="[^"]*\bbevel\b/);
  assert.deepEqual(table.map(([, sel]) => sel).filter((sel) => /\.tile \.bevel|\.button\b/.test(sel)), [], 'sound.js: no gray button is left in a card and no .button on this page');
  assert.deepEqual(rulesIn().flatMap((r) => r.sels).filter((s) => /^\.(cue|tile[\w-]*) \.bevel/.test(s)), [], 'style.css');
});

test('the cards stay readable: text is ink on white or ice at 4.5 to 1 and the mono status is deep or ink', () => {
  for (const face of ['--white', '--icy']) assert.ok(ratio(resolve('var(--ink)'), resolve(`var(${face})`)) >= 4.5);
  assert.ok(ratio(resolve(declared('.status').color), resolve('var(--white)')) >= 4.5);
  assert.ok(ratio(resolve(declared('.status').color), resolve('var(--icy)')) >= 4.5);
});

test('the only tabs are the three notes and the two updates, the cards replaced the old ones', () => {
  assert.equal((html.match(/role="tab"/g) ?? []).length, 5);
  assert.equal((html.match(/class="bevel note-tab"/g) ?? []).length, 5);
});
