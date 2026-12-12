import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections, motion } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const meet = sections().find((s) => s.cls === 'meet').html;
const tile = (name) => meet.match(new RegExp(`<article class="tile tile-${name} [\\s\\S]*?</article>`))?.[0] ?? '';
const rects = (s) => (s.match(/<rect/g) || []).length;
const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const root = declared(':root');
const len = (v) => (v.startsWith('var(') ? px(root[v.match(/var\((--[\w-]+)\)/)[1]]) : px(v));

test('the dashed hearts doodle tile is gone, and nothing on the page has a dashed border', () => {
  assert.doesNotMatch(html, /tile-doodle|class="doodle"/);
  assert.doesNotMatch(css, /tile-doodle|\.doodle\b|dashed/);
  assert.equal((meet.match(/<article class="tile /g) || []).length, 4);
  assert.doesNotMatch(meet, /<aside class="tile/, 'every grid piece is a window now');
});

test('the grid has room to breathe and no holes: a wide gap, a roomy card, and the four cards fill every cell at two and at three columns', () => {
  for (const rem of [48, 64]) assert.ok(len(declaredAt('.bento', rem).gap) >= 32, `${rem}rem: a 32px gap`);
  assert.ok(len(declaredAt('.tile-body', 90)['--pad']) >= 32, 'a roomy card on a laptop');
  assert.ok(len(declaredAt('.bento', 23.4).gap) >= 24);
  const wide = (html.match(/<article class="tile [^"]*tile-wide(?![\w-])/g) ?? []).length;
  for (const [rem, cols] of [[90, 3], [60, 2]]) {
    const cells = rem === 90 ? 3 + 3 : 4 + (declaredAt('.tile-wide', rem)['grid-column'] === 'span 2' ? wide : 0);
    assert.equal(cells % cols, 0, `${rem}rem: ${cells} cells fill ${cols} columns with no hole`);
    assert.equal(declaredAt('.bento', rem)['grid-auto-flow'], 'dense', `${rem}rem: a small card slides up beside a wide one, so no cell is left empty`);
  }
  assert.equal(wide, 2);
  assert.equal(declaredAt('.tile-wide', 60)['grid-column'], 'span 2');
  assert.equal(declaredAt('.tile-wide', 23.4)['grid-column'], undefined, 'one column on a phone');
});

test('ringing the alarm is easy to find and loud to see: a big pink bevel button, and while it rings the digits flash, the bubbles pop and the clock shakes', () => {
  const btn = declared('.ring-btn');
  assert.equal(btn.background, 'var(--pink)');
  assert.equal(btn['font-weight'], '700');
  assert.ok(px(btn['min-height']) >= 48);
  assert.equal(declared('.bevel')['border-radius'], '0', 'still a square Win98 bevel');
  const clock = rulesIn(motion).find((r) => r.sels.includes('.ringing .clock'));
  assert.match(clock.decls.animation, /flash \.6s steps\(1\)/, 'the digits flash');
  assert.match(clock.decls.animation, /shake \.6s steps\(1\)/, 'and the 7:00 shakes');
  assert.ok(rulesIn(motion).find((r) => r.sels.includes('.ringing .noise')).decls.animation.startsWith('bubble-pop'));
  assert.equal(rulesIn(motion).find((r) => r.sels.some((s) => s.startsWith('.tile-alarm:has'))), undefined, 'the whole card stays still');
});

