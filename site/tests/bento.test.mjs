import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { table } from '../sound.js';

const meet = sections().find((s) => s.cls === 'meet')?.html ?? '';
const tiles = [...meet.matchAll(/<article class="tile ([^"]*)"([^>]*)>([\s\S]*?)<\/article>/g)].map((m) => ({ cls: m[1].split(/\s+/), attrs: m[2], body: m[3] }));
const tile = (name) => tiles.find((t) => t.cls.includes(`tile-${name}`));
const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');

test('John 2026-12-23: the windows tell the pitch in order: the fix, mornings, desk, hallway, shelf, who it is for, so far, then the stickers for fun', () => {
  assert.deepEqual(tiles.map((t) => t.cls[0]), ['tile-far', 'tile-alarm', 'tile-study', 'tile-checkin', 'tile-cheer', 'tile-who', 'tile-sofar', 'tile-stickers']);
  assert.match(tile('alarm').attrs, /id="alarm"/, 'the see the alarm link and the bar link land here');
  assert.doesNotMatch(html, /class="steps"|class="step\b|how-title/, 'the stock three step row is gone');
});

test('on a laptop the alarm fills the whole row and the three small rooms share the row under it; two windows sit side by side on a tablet, and a phone stacks them all', () => {
  assert.equal(declared('.tile-alarm', desk)['grid-area'], '3/2/4/5', 'the alarm is the main demo and spans the whole row');
  const day = declared('.day', desk);
  assert.deepEqual([day['grid-area'], day.display, day['grid-template-columns']], ['4/2/5/5', 'grid', 'repeat(3,minmax(0,1fr))'], 'John 2026-12-23: desk, hallway and shelf are one row of three equal windows');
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

test('each card is a Win98 window: a title bar with a plain name, a matte face, a crisp 2px deep indigo border and a short soft shadow', () => {
  for (const t of tiles) {
    assert.match(t.body, /^\s*<div class="window-bar"(?: id="[a-z-]+")?><span class="window-name">[^<]+<\/span><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><\/div>/);
    const [, label] = t.attrs.match(/aria-labelledby="([a-z]+-title)"/);
    assert.match(t.body, new RegExp(`<h[23] id="${label}">`), 'a screen reader hears the title that is really there');
  }
  assert.deepEqual(tiles.map((t) => t.body.match(/window-name">([^<]+)/)[1]), ['the fix', 'mornings', 'desk', 'front door', 'shelf', 'who it&#39;s for', 'so far', 'stickers'], 'John 2026-12-23: each name says which part of the pitch it is');
  const card = declared('.tile');
  assert.ok(['var(--white)', 'var(--icy)'].includes(card.background), `matte ${card.background}`);
  assert.equal(card.border, '2px solid var(--deep)', 'every card edge is 2px, one colour');
  assert.ok(card['box-shadow'].startsWith('var(--bevel),'), 'John 2026-12-22: a card is a Win98 window now, so it wears the same raised edge as the note window');
  const shadow = card['box-shadow'].replace('var(--bevel),', '').replace('var(--lift)', declared(':root')['--lift']);
  const m = shadow.match(/^0 (\d+)px (\d+)px rgba\(20,28,51,(\.\d+)\)$/);
  assert.ok(m, `a plain ink shadow: ${shadow}`);
  assert.ok(+m[1] <= 8 && +m[2] <= 20 && +m[3] <= 0.2, 'short, soft and faint');
  assert.equal(card['border-radius'], '0', 'square like Windows');
});

test('soft shadows live only on cards, windows and the round bubble; toys and stickers stay flat', () => {
  const soft = rulesIn().filter((r) => /var\(--lift\)|rgba\(/.test(r.decls['box-shadow'] ?? '')).flatMap((r) => r.sels).filter((s) => !/\.glossy/.test(s));
  assert.deepEqual(soft.sort(), ['.tile', '.welcome', '.window'], 'the glass is drawn as pictures; John 2026-12-22, replicate nostalgiasoup: the welcome window lifts like the others');
  for (const flat of ['.mountain', '.time-machine', '.toy', '.gif']) assert.doesNotMatch(declared(flat)['box-shadow'] ?? '', /rgba/, `${flat} is flat`);
});

test('the card buttons click like Win98 windows', () => {
  const row = table.find(([ev, sel]) => ev === 'click' && sel === '.tile .bevel');
  assert.equal(row?.[2], 'winbtn');
  assert.ok(table.indexOf(row) > table.findIndex(([, sel]) => sel === '.ring-btn'), 'the alarm call still wins for its own button');
  assert.ok(table.indexOf(row) < table.findIndex(([, sel]) => sel === 'a[href], .button'));
});

test('the cards stay readable: text is ink on white or ice at 4.5 to 1 and the mono status is deep or ink', () => {
  for (const face of ['--white', '--icy']) assert.ok(ratio(resolve('var(--ink)'), resolve(`var(${face})`)) >= 4.5);
  assert.ok(ratio(resolve(declared('.status').color), resolve('var(--white)')) >= 4.5);
  assert.ok(ratio(resolve(declared('.status').color), resolve('var(--icy)')) >= 4.5);
});

test('the only tabs are the two founder notes and the two updates, the cards replaced the old ones', () => {
  assert.equal((html.match(/role="tab"/g) ?? []).length, 4);
  assert.equal((html.match(/class="bevel note-tab"/g) ?? []).length, 4);
});
