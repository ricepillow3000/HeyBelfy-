import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, sections } from './source.mjs';
import { declared, declaredAt, rulesIn, strays } from './css.mjs';
import { resolve, ratio, logo } from './colour.mjs';
import { table } from '../sound.js';
import { boot, node } from './boot.mjs';

const meet = sections().find((s) => s.cls === 'meet')?.html ?? '';
const tiles = [...meet.matchAll(/<article class="tile ([^"]*)"([^>]*)>([\s\S]*?)<\/article>/g)].map((m) => ({ cls: m[1].split(/\s+/), attrs: m[2], body: m[3] }));
const tile = (name) => tiles.find((t) => t.cls.includes(`tile-${name}`));
const text = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&[a-z]+;/g, ' ').replace(/\s+/g, ' ').trim();

test('a bento of four capability cards replaces the three step row: alarm wide, then desk, shelf and door as small rooms', () => {
  assert.match(meet, /<p class="eyebrow">what she does<\/p>/);
  assert.match(meet, /<h2 id="meet-title">she lives in your room<\/h2>/);
  assert.match(meet, /<p class="lede">a little friend for every corner<\/p>/);
  assert.equal(tiles.length, 4);
  assert.deepEqual(tiles.map((t) => t.cls.filter((c) => c !== 'tile' && c !== 'reveal' && !c.startsWith('rv-'))), [['tile-alarm', 'tile-wide'], ['tile-study'], ['tile-cheer'], ['tile-checkin', 'tile-wide']]);
  assert.match(tile('alarm').attrs, /id="alarm"/, 'the see the alarm pill and the bar link land here');
  assert.doesNotMatch(html, /class="steps"|class="step\b|how-title/, 'the stock three step row is gone');
});

test('the grid has the alarm across the full row and three equal windows under it on a laptop, no tall card, and stacks on a phone', () => {
  const grid = declaredAt('.bento', 90);
  assert.equal(grid.display, 'grid');
  assert.equal(grid['grid-template-columns'], 'repeat(3,minmax(0,1fr))');
  assert.equal(declaredAt('.tile-alarm', 90)['grid-column'], 'span 3', 'the alarm is the main demo and spans the whole row');
  assert.equal(declaredAt('.tile-checkin', 90)['grid-column'], 'span 1', 'then desk, shelf and door sit side by side, three equal windows');
  assert.equal(declaredAt('.tile-wide', 60)['grid-column'], 'span 2', 'on a tablet the alarm and the door are wide, the desk and shelf share a row');
  assert.equal(declaredAt('.tile-tall', 90)['grid-row'], undefined, 'no tall card that stretches over blank');
  assert.doesNotMatch(html, /tile-tall/);
  assert.equal(declaredAt('.bento', 23.4)['grid-template-columns'], 'minmax(0,1fr)');
  assert.equal(declaredAt('.tile-wide', 23.4)['grid-column'], undefined);
});

test('each card is a Win98 window: a title bar in the pixel face, a matte face, a crisp 2px deep indigo border and a short soft shadow', () => {
  for (const t of tiles) {
    assert.match(t.body, /<div class="window-bar"><span class="window-name">[a-z ]+<\/span><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><i aria-hidden="true"><\/i><\/div>/);
    assert.match(t.attrs, /aria-labelledby="[a-z]+-title"/);
  }
  assert.deepEqual(tiles.map((t) => t.body.match(/window-name">([^<]+)/)[1]), ['bedroom', 'desk', 'shelf', 'hallway']);
  const card = declared('.tile');
  assert.ok(['var(--white)', 'var(--icy)'].includes(card.background), `matte ${card.background}`);
  assert.equal(card.border, '2px solid var(--deep)', 'every card edge is 2px, one colour');
  const shadow = card['box-shadow'].replace('var(--lift)', declared(':root')['--lift']);
  const m = shadow.match(/^0 (\d+)px (\d+)px rgba\(20,28,51,(\.\d+)\)$/);
  assert.ok(m, `a plain ink shadow: ${shadow}`);
  assert.ok(+m[1] <= 8 && +m[2] <= 20 && +m[3] <= 0.2, 'short, soft and faint');
  assert.equal(card['border-radius'], '0', 'square like Windows');
  assert.deepEqual(strays(), [], 'no gradient on a card face; only windows, title bars and the taskbar shine');
});

test('soft shadows live only on cards, windows and the round bubble; toys and stickers stay flat', () => {
  const soft = rulesIn().filter((r) => /var\(--lift\)|rgba\(/.test(r.decls['box-shadow'] ?? '')).flatMap((r) => r.sels).filter((s) => !/\.glossy/.test(s));
  assert.deepEqual(soft.sort(), ['.crt::after', '.tile', '.window'], 'the glass is drawn as pictures, with only the soft vignette of the screen edge');
  for (const flat of ['.mountain', '.nokia', '.toy', '.word-note']) assert.doesNotMatch(declared(flat)['box-shadow'] ?? '', /rgba/, `${flat} is flat`);
});

test('each card has hand made pixel art, not a stock icon: a room file and the pixel Belfy, both crisp and in logo colours only', () => {
  for (const t of tiles) {
    assert.match(t.body, /<img class="room" src="img\/room-\w+\.svg" width="160" height="96" alt=""/, `${t.cls[1]} has its room art`);
    assert.match(t.body, /<img src="img\/belfy-pixel\.svg" width="32" height="32" alt=""/, 'and her pixel sprite');
    assert.doesNotMatch(t.body, /<use|<symbol|\.png|\.jpg/, 'no stock icons or photos');
  }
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

test('app.js has no tab code left, the cards replaced it', () => {
  assert.doesNotMatch(js, /role=tab|aria-selected|tablist/);
  assert.doesNotMatch(html, /role="tab/);
});
