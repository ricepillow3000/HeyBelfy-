import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections, motion } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const meet = sections().find((s) => s.cls === 'meet').html;
const cards = [...meet.matchAll(/<article class="tile (tile-[\w-]+)([^"]*)"/g)].map(([, name, rest]) => ({ name, wide: rest.includes('tile-wide') }));
const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const root = declared(':root');
const len = (v) => (v.startsWith('var(') ? px(root[v.match(/var\((--[\w-]+)\)/)[1]]) : px(v));

test('John 2026-12-23: the dashed hearts doodle tile is gone, nothing has a dashed border, and the pitch adds four windows, so there are eight cards, with so far right after the fix since 2026-12-27', () => {
  assert.doesNotMatch(html, /tile-doodle|class="doodle"/);
  assert.doesNotMatch(css, /tile-doodle|\.doodle\b|dashed/);
  assert.deepEqual(cards.map((c) => c.name), ['tile-far', 'tile-sofar', 'tile-alarm', 'tile-study', 'tile-checkin', 'tile-cheer', 'tile-who', 'tile-stickers']);
  assert.doesNotMatch(meet, /<aside class="tile/, 'every grid piece is a window now');
});

test('John 2026-12-23: the new pitch cards have room to breathe and no holes: a wide gap, padded words, and every row is full wherever there are two columns', () => {
  for (const rem of [48, 64]) assert.ok(len(declaredAt('.bento', rem).gap) >= 32, `${rem}rem: a 32px gap`);
  assert.ok(len(declaredAt('.bento', 23.4).gap) >= 24);
  for (const rem of [23.4, 60, 90]) assert.equal(len(declaredAt('.say', rem).padding), 16, 'words keep 16px off the window edge');
  for (const rem of [60, 90]) {
    assert.equal(declaredAt('.bento', rem)['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
    const holes = [];
    let filled = 0;
    for (const { name, wide } of cards) {
      const span = (declaredAt(`.${name}`, rem)['grid-column'] ?? (wide && declaredAt('.tile-wide', rem)['grid-column'])) === 'span 2' ? 2 : 1;
      if (filled + span > 2) {
        holes.push(`before ${name}`);
        filled = 0;
      }
      filled = (filled + span) % 2;
    }
    if (filled) holes.push('at the end');
    assert.deepEqual(holes, [], `${rem}rem: an empty cell sits in the grid`);
  }
  assert.equal(declaredAt('.tile-wide', 23.4)['grid-column'], undefined, 'one column on a phone');
});

test('John 2026-12-23, she never talks and the rooms are photos: ringing the alarm is easy to find and loud to see: a big drawn button, and while it rings the clock face flashes, the clock shakes, the waves beep and the photo gets light', () => {
  const [, w, h] = html.match(/<button class="drawn ring-btn" type="button"><img src="img\/ring-alarm\.svg" width="(\d+)" height="(\d+)" alt="ring the alarm"><\/button>/);
  assert.ok(len(declared('.ring-btn').width) >= 200, 'as wide as the join in the form');
  assert.ok((len(declared('.ring-btn').width) * h) / w >= 44, 'and tall enough for a thumb');
  const clock = rulesIn(motion).find((r) => r.sels.includes('.ringing .clock'));
  assert.match(clock.decls.animation, /flash \.6s steps\(1\)/, 'the clock face flashes');
  assert.match(clock.decls.animation, /shake \.6s steps\(1\)/, 'and the whole clock shakes');
  assert.match(declared('.ringing .waves', motion).animation, /^beep /);
  assert.match(declared('.ringing .room', motion).animation, /^dawn /);
  assert.equal(rulesIn(motion).find((r) => r.sels.some((s) => s.startsWith('.tile-alarm:has'))), undefined, 'the whole card stays still');
});
